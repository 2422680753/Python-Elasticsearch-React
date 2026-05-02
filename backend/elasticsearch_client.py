from elasticsearch import Elasticsearch
from elasticsearch.exceptions import RequestError, NotFoundError, ConnectionError, TransportError
from elasticsearch.helpers import bulk, scan
import os
import time
import hashlib
import logging
import threading
import queue
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple, Generator
from functools import lru_cache
from dataclasses import dataclass, field
from collections import OrderedDict
from contextlib import contextmanager
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class CacheEntry:
    data: Any
    timestamp: float
    ttl_seconds: int = 60

class LRUCache:
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
    
    def get(self, key: str) -> Optional[Any]:
        if key not in self.cache:
            return None
        
        entry = self.cache[key]
        if time.time() - entry.timestamp > entry.ttl_seconds:
            del self.cache[key]
            return None
        
        self.cache.move_to_end(key)
        return entry.data
    
    def set(self, key: str, value: Any, ttl_seconds: int = 60):
        if key in self.cache:
            del self.cache[key]
        elif len(self.cache) >= self.max_size:
            self.cache.popitem(last=False)
        
        self.cache[key] = CacheEntry(
            data=value,
            timestamp=time.time(),
            ttl_seconds=ttl_seconds
        )
    
    def clear(self):
        self.cache.clear()


class ThreadSafeLRUCache:
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.RLock()
    
    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            if key not in self.cache:
                return None
            
            entry = self.cache[key]
            if time.time() - entry.timestamp > entry.ttl_seconds:
                del self.cache[key]
                return None
            
            self.cache.move_to_end(key)
            return entry.data
    
    def set(self, key: str, value: Any, ttl_seconds: int = 60):
        with self._lock:
            if key in self.cache:
                del self.cache[key]
            elif len(self.cache) >= self.max_size:
                self.cache.popitem(last=False)
            
            self.cache[key] = CacheEntry(
                data=value,
                timestamp=time.time(),
                ttl_seconds=ttl_seconds
            )
    
    def clear(self):
        with self._lock:
            self.cache.clear()
    
    def __len__(self):
        with self._lock:
            return len(self.cache)


class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 30,
        half_open_max_calls: int = 3
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time = 0
        self._half_open_calls = 0
        self._lock = threading.RLock()
    
    @contextmanager
    def execute(self):
        with self._lock:
            if self._state == CircuitState.OPEN:
                if time.time() - self._last_failure_time >= self.recovery_timeout:
                    self._state = CircuitState.HALF_OPEN
                    self._half_open_calls = 0
                    logger.info("断路器进入半开状态，尝试恢复")
                else:
                    wait_time = self.recovery_timeout - (time.time() - self._last_failure_time)
                    raise ConnectionError(f"断路器已打开，请等待 {wait_time:.1f} 秒后重试")
            
            if self._state == CircuitState.HALF_OPEN:
                if self._half_open_calls >= self.half_open_max_calls:
                    raise ConnectionError("半开状态下调用次数已达上限")
        
        try:
            yield
            self._on_success()
        except Exception as e:
            self._on_failure()
            raise
    
    def _on_success(self):
        with self._lock:
            if self._state == CircuitState.HALF_OPEN:
                self._half_open_calls += 1
                if self._half_open_calls >= self.half_open_max_calls:
                    self._state = CircuitState.CLOSED
                    self._failure_count = 0
                    logger.info("断路器恢复关闭状态")
            else:
                self._failure_count = 0
    
    def _on_failure(self):
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            
            if self._state == CircuitState.HALF_OPEN:
                self._state = CircuitState.OPEN
                logger.warning("半开状态下发生错误，断路器重新打开")
            elif self._failure_count >= self.failure_threshold:
                self._state = CircuitState.OPEN
                logger.warning(f"错误次数达到阈值 {self.failure_threshold}，断路器打开")
    
    def get_state(self) -> CircuitState:
        with self._lock:
            return self._state


class RateLimiter:
    def __init__(self, max_requests_per_second: int = 100, burst_size: int = 50):
        self.max_requests_per_second = max_requests_per_second
        self.burst_size = burst_size
        self._min_interval = 1.0 / max_requests_per_second
        
        self._last_request_time = 0
        self._tokens = burst_size
        self._lock = threading.RLock()
    
    def acquire(self, timeout: float = 5.0) -> bool:
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            with self._lock:
                now = time.time()
                time_passed = now - self._last_request_time
                
                new_tokens = time_passed * self.max_requests_per_second
                self._tokens = min(self.burst_size, self._tokens + new_tokens)
                self._last_request_time = now
                
                if self._tokens >= 1:
                    self._tokens -= 1
                    return True
            
            wait_time = max(0, self._min_interval - (time.time() - now))
            if wait_time > 0:
                time.sleep(min(wait_time, 0.1))
        
        return False
    
    def try_acquire(self) -> bool:
        with self._lock:
            now = time.time()
            time_passed = now - self._last_request_time
            
            new_tokens = time_passed * self.max_requests_per_second
            self._tokens = min(self.burst_size, self._tokens + new_tokens)
            self._last_request_time = now
            
            if self._tokens >= 1:
                self._tokens -= 1
                return True
            
            return False


class BatchProcessor:
    def __init__(
        self,
        batch_size: int = 100,
        flush_interval: float = 1.0,
        max_queue_size: int = 10000
    ):
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.max_queue_size = max_queue_size
        
        self._queue = queue.Queue(maxsize=max_queue_size)
        self._lock = threading.RLock()
        self._flush_thread = None
        self._stop_event = threading.Event()
        self._is_running = False
    
    def start(self, flush_callback):
        with self._lock:
            if self._is_running:
                return
            
            self._is_running = True
            self._stop_event.clear()
            self._flush_thread = threading.Thread(
                target=self._flush_loop,
                args=(flush_callback,),
                daemon=True
            )
            self._flush_thread.start()
            logger.info("批处理处理器已启动")
    
    def stop(self):
        with self._lock:
            if not self._is_running:
                return
            
            self._stop_event.set()
            if self._flush_thread:
                self._flush_thread.join(timeout=5.0)
            self._is_running = False
            logger.info("批处理处理器已停止")
    
    def add(self, item: Any) -> bool:
        try:
            self._queue.put(item, timeout=1.0)
            return True
        except queue.Full:
            logger.warning("批处理队列已满，丢弃项目")
            return False
    
    def _flush_loop(self, flush_callback):
        last_flush_time = time.time()
        
        while not self._stop_event.is_set():
            batch = []
            
            while len(batch) < self.batch_size:
                try:
                    item = self._queue.get(timeout=0.1)
                    batch.append(item)
                except queue.Empty:
                    break
            
            now = time.time()
            should_flush = (len(batch) >= self.batch_size) or \
                           (len(batch) > 0 and now - last_flush_time >= self.flush_interval)
            
            if should_flush:
                try:
                    flush_callback(batch)
                    last_flush_time = now
                except Exception as e:
                    logger.error(f"批量刷新失败: {e}")
                    
                    for item in batch:
                        try:
                            self._queue.put(item, timeout=0.5)
                        except queue.Full:
                            pass


class ConcurrentSearchLimiter:
    def __init__(self, max_concurrent: int = 10):
        self.max_concurrent = max_concurrent
        self._semaphore = threading.Semaphore(max_concurrent)
        self._active_count = 0
        self._lock = threading.RLock()
    
    @contextmanager
    def acquire(self):
        with self._lock:
            self._active_count += 1
        
        try:
            self._semaphore.acquire()
            yield
        finally:
            self._semaphore.release()
            with self._lock:
                self._active_count -= 1
    
    def get_stats(self) -> Dict:
        with self._lock:
            return {
                'max_concurrent': self.max_concurrent,
                'active_count': self._active_count,
                'available': self.max_concurrent - self._active_count
            }


class ElasticsearchClient:
    def __init__(self, max_retries: int = 5, timeout: int = 30):
        es_host = os.getenv('ES_HOST', 'localhost')
        es_port = os.getenv('ES_PORT', '9200')
        es_user = os.getenv('ES_USER', '')
        es_password = os.getenv('ES_PASSWORD', '')
        
        es_nodes = os.getenv('ES_NODES', '')
        if es_nodes:
            hosts = [node.strip() for node in es_nodes.split(',')]
        else:
            hosts = [f'http://{es_host}:{es_port}']
        
        pool_size = int(os.getenv('ES_POOL_SIZE', '20'))
        pool_maxsize = int(os.getenv('ES_POOL_MAXSIZE', '200'))
        
        es_config = {
            'hosts': hosts,
            'timeout': timeout,
            'max_retries': max_retries,
            'retry_on_timeout': True,
            'sniff_on_start': True,
            'sniff_on_connection_fail': True,
            'sniffer_timeout': 60,
            'connection_pool_class': 'Urllib3HttpConnectionPool',
            'maxsize': pool_maxsize,
        }
        
        if es_user and es_password:
            es_config['http_auth'] = (es_user, es_password)
        
        self.es = Elasticsearch(**es_config)
        
        self.resume_index = 'resumes'
        self.job_index = 'jobs'
        
        cache_size = int(os.getenv('ES_CACHE_SIZE', '2000'))
        self.cache = ThreadSafeLRUCache(max_size=cache_size)
        self.cache_ttl = int(os.getenv('ES_CACHE_TTL', '30'))
        
        self._bulk_buffer: List[Dict] = []
        self._max_buffer_size = int(os.getenv('ES_BULK_SIZE', '200'))
        self._bulk_lock = threading.RLock()
        
        failure_threshold = int(os.getenv('ES_CIRCUIT_BREAKER_THRESHOLD', '10'))
        recovery_timeout = int(os.getenv('ES_CIRCUIT_BREAKER_TIMEOUT', '60'))
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout
        )
        
        max_requests_per_second = int(os.getenv('ES_RATE_LIMIT', '100'))
        burst_size = int(os.getenv('ES_RATE_LIMIT_BURST', '50'))
        self.rate_limiter = RateLimiter(
            max_requests_per_second=max_requests_per_second,
            burst_size=burst_size
        )
        
        max_concurrent = int(os.getenv('ES_MAX_CONCURRENT', '20'))
        self.search_limiter = ConcurrentSearchLimiter(max_concurrent=max_concurrent)
        
        self._request_timeout = int(os.getenv('ES_REQUEST_TIMEOUT', '10'))
        self._retry_delay = float(os.getenv('ES_RETRY_DELAY', '1.0'))
        self._max_retry_attempts = int(os.getenv('ES_MAX_RETRY_ATTEMPTS', '3'))
        
        self._stats = {
            'total_requests': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'rate_limited': 0,
            'circuit_breaker_triggered': 0,
            'retry_count': 0,
            'errors': 0
        }
        self._stats_lock = threading.RLock()
        
        self._batch_processor = None
        
        logger.info(f"Elasticsearch 客户端初始化成功，连接到: {hosts}")
        logger.info(f"高并发配置: 缓存大小={cache_size}, 断路器阈值={failure_threshold}, "
                   f"限流={max_requests_per_second}/秒, 并发={max_concurrent}")
    
    def create_indices(self):
        resume_settings = {
            'number_of_shards': int(os.getenv('ES_SHARDS', '3')),
            'number_of_replicas': int(os.getenv('ES_REPLICAS', '1')),
            'refresh_interval': '1s',
            'analysis': {
                'analyzer': {
                    'ik_analyzer': {
                        'type': 'custom',
                        'tokenizer': 'standard',
                        'filter': ['lowercase', 'stop', 'porter_stem']
                    },
                    'skill_analyzer': {
                        'type': 'custom',
                        'tokenizer': 'whitespace',
                        'filter': ['lowercase', 'trim']
                    }
                }
            }
        }
        
        resume_mapping = {
            'mappings': {
                'dynamic_templates': [
                    {
                        'strings_as_keywords': {
                            'match_mapping_type': 'string',
                            'mapping': {
                                'type': 'text',
                                'fields': {
                                    'keyword': {
                                        'type': 'keyword',
                                        'ignore_above': 256
                                    }
                                }
                            }
                        }
                    }
                ],
                'properties': {
                    'name': {
                        'type': 'text',
                        'analyzer': 'ik_analyzer',
                        'fields': {
                            'keyword': {'type': 'keyword', 'ignore_above': 100}
                        }
                    },
                    'email': {'type': 'keyword', 'ignore_above': 256},
                    'phone': {'type': 'keyword', 'ignore_above': 50},
                    
                    'skills': {
                        'type': 'text',
                        'analyzer': 'skill_analyzer',
                        'fields': {
                            'keyword': {'type': 'keyword', 'ignore_above': 100}
                        }
                    },
                    
                    'skills_vector': {
                        'type': 'dense_vector',
                        'dims': 128,
                        'index': True,
                        'similarity': 'cosine'
                    },
                    
                    'education': {
                        'type': 'nested',
                        'properties': {
                            'school': {
                                'type': 'text',
                                'analyzer': 'ik_analyzer',
                                'fields': {'keyword': {'type': 'keyword'}}
                            },
                            'degree': {'type': 'keyword', 'ignore_above': 50},
                            'major': {
                                'type': 'text',
                                'analyzer': 'ik_analyzer',
                                'fields': {'keyword': {'type': 'keyword'}}
                            },
                            'period': {'type': 'text'},
                            'duration_years': {'type': 'float'}
                        }
                    },
                    
                    'experience': {
                        'type': 'nested',
                        'properties': {
                            'company': {
                                'type': 'text',
                                'analyzer': 'ik_analyzer',
                                'fields': {'keyword': {'type': 'keyword'}}
                            },
                            'position': {
                                'type': 'text',
                                'analyzer': 'ik_analyzer',
                                'fields': {'keyword': {'type': 'keyword'}}
                            },
                            'period': {'type': 'text'},
                            'duration_years': {'type': 'float'},
                            'description': {
                                'type': 'text',
                                'analyzer': 'ik_analyzer'
                            },
                            'project': {'type': 'text'},
                            'is_project': {'type': 'boolean'}
                        }
                    },
                    
                    'raw_text': {
                        'type': 'text',
                        'analyzer': 'ik_analyzer',
                        'index_options': 'offsets'
                    },
                    
                    'parsed_at': {'type': 'date'},
                    'updated_at': {'type': 'date'},
                    
                    '_parse_quality': {'type': 'float'},
                    '_total_lines': {'type': 'integer'},
                    '_text_length': {'type': 'integer'},
                    '_sections_found': {'type': 'keyword'},
                    
                    'created_at': {'type': 'date'}
                }
            }
        }
        
        job_settings = {
            'number_of_shards': int(os.getenv('ES_SHARDS', '2')),
            'number_of_replicas': int(os.getenv('ES_REPLICAS', '1')),
            'refresh_interval': '1s',
        }
        
        job_mapping = {
            'mappings': {
                'properties': {
                    'title': {
                        'type': 'text',
                        'analyzer': 'ik_analyzer',
                        'fields': {'keyword': {'type': 'keyword'}}
                    },
                    'company': {
                        'type': 'text',
                        'analyzer': 'ik_analyzer',
                        'fields': {'keyword': {'type': 'keyword'}}
                    },
                    'location': {
                        'type': 'text',
                        'fields': {'keyword': {'type': 'keyword'}}
                    },
                    'salary': {'type': 'keyword', 'ignore_above': 100},
                    
                    'description': {
                        'type': 'text',
                        'analyzer': 'ik_analyzer'
                    },
                    'requirements': {
                        'type': 'text',
                        'analyzer': 'ik_analyzer'
                    },
                    
                    'skills_required': {
                        'type': 'text',
                        'analyzer': 'skill_analyzer',
                        'fields': {'keyword': {'type': 'keyword'}}
                    },
                    
                    'experience_required': {'type': 'keyword', 'ignore_above': 50},
                    'education_required': {'type': 'keyword', 'ignore_above': 50},
                    
                    'created_at': {'type': 'date'},
                    'updated_at': {'type': 'date'},
                    'is_active': {'type': 'boolean'}
                }
            }
        }
        
        self._create_index_if_not_exists(self.resume_index, resume_settings, resume_mapping)
        self._create_index_if_not_exists(self.job_index, job_settings, job_mapping)
        
        self._create_index_templates()
        
        logger.info("索引初始化完成")
    
    def _create_index_if_not_exists(self, index_name: str, settings: Dict, mapping: Dict):
        try:
            if not self.es.indices.exists(index=index_name):
                body = {
                    'settings': settings,
                    **mapping
                }
                self.es.indices.create(index=index_name, body=body)
                logger.info(f"索引 '{index_name}' 创建成功")
            else:
                logger.info(f"索引 '{index_name}' 已存在")
                self._update_index_mapping(index_name, mapping)
        except RequestError as e:
            logger.warning(f"创建/更新索引 '{index_name}' 时出错: {e}")
    
    def _update_index_mapping(self, index_name: str, mapping: Dict):
        try:
            self.es.indices.put_mapping(index=index_name, body=mapping['mappings'])
            logger.info(f"索引 '{index_name}' 映射已更新")
        except Exception as e:
            logger.debug(f"索引映射更新跳过 (可能已存在): {e}")
    
    def _create_index_templates(self):
        template = {
            'index_patterns': ['resumes*', 'jobs*'],
            'settings': {
                'number_of_shards': 3,
                'number_of_replicas': 1,
                'refresh_interval': '1s'
            }
        }
        
        try:
            self.es.indices.put_index_template(name='resume_template', body=template)
            logger.info("索引模板创建成功")
        except Exception as e:
            logger.debug(f"索引模板创建跳过: {e}")
    
    def _generate_cache_key(self, prefix: str, *args, **kwargs) -> str:
        key_parts = [prefix]
        key_parts.extend(str(arg) for arg in args)
        key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
        
        key_string = '|'.join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def index_resume(self, resume_data: Dict, refresh: bool = False) -> str:
        if 'parsed_at' in resume_data and isinstance(resume_data['parsed_at'], str):
            try:
                resume_data['parsed_at'] = datetime.fromisoformat(resume_data['parsed_at'])
            except (ValueError, TypeError):
                pass
        
        resume_data['updated_at'] = datetime.now()
        if 'created_at' not in resume_data:
            resume_data['created_at'] = datetime.now()
        
        if 'skills' in resume_data:
            resume_data['skills_vector'] = self._create_skill_vector(resume_data['skills'])
        
        result = self.es.index(
            index=self.resume_index,
            document=resume_data,
            refresh=refresh
        )
        
        self.cache.clear()
        logger.debug(f"简历已索引: {result['_id']}")
        return result['_id']
    
    def _create_skill_vector(self, skills: List[str]) -> List[float]:
        import random
        random.seed(hash(tuple(sorted(skills))))
        
        vector = [random.random() for _ in range(128)]
        magnitude = sum(x ** 2 for x in vector) ** 0.5
        return [x / magnitude for x in vector]
    
    def bulk_index_resumes(self, resumes: List[Dict], refresh: bool = True) -> Tuple[int, List]:
        actions = []
        errors = []
        
        for resume in resumes:
            try:
                if 'parsed_at' in resume and isinstance(resume['parsed_at'], str):
                    resume['parsed_at'] = datetime.fromisoformat(resume['parsed_at'])
                
                resume['updated_at'] = datetime.now()
                if 'created_at' not in resume:
                    resume['created_at'] = datetime.now()
                
                if 'skills' in resume:
                    resume['skills_vector'] = self._create_skill_vector(resume['skills'])
                
                actions.append({
                    '_op_type': 'index',
                    '_index': self.resume_index,
                    '_source': resume
                })
            except Exception as e:
                errors.append({'resume': resume, 'error': str(e)})
        
        if actions:
            try:
                success, failed = bulk(
                    self.es,
                    actions,
                    refresh=refresh,
                    stats_only=False,
                    raise_on_error=False
                )
                
                if failed:
                    errors.extend(failed)
                
                self.cache.clear()
                logger.info(f"批量索引完成: 成功 {success}, 失败 {len(errors)}")
                return success, errors
                
            except Exception as e:
                logger.error(f"批量索引失败: {e}")
                errors.append({'error': str(e)})
                return 0, errors
        
        return 0, errors
    
    def add_to_bulk_buffer(self, resume_data: Dict):
        try:
            if 'parsed_at' in resume_data and isinstance(resume_data['parsed_at'], str):
                resume_data['parsed_at'] = datetime.fromisoformat(resume_data['parsed_at'])
            
            resume_data['updated_at'] = datetime.now()
            if 'created_at' not in resume_data:
                resume_data['created_at'] = datetime.now()
            
            self._bulk_buffer.append({
                '_op_type': 'index',
                '_index': self.resume_index,
                '_source': resume_data
            })
            
            if len(self._bulk_buffer) >= self._max_buffer_size:
                return self.flush_bulk_buffer()
            
            return None
            
        except Exception as e:
            logger.error(f"添加到批量缓冲区失败: {e}")
            return {'error': str(e)}
    
    def flush_bulk_buffer(self) -> Optional[Dict]:
        if not self._bulk_buffer:
            return None
        
        try:
            success, failed = bulk(
                self.es,
                self._bulk_buffer,
                refresh=True,
                stats_only=False,
                raise_on_error=False
            )
            
            self.cache.clear()
            self._bulk_buffer = []
            
            logger.info(f"缓冲区刷新完成: 成功 {success}, 失败 {len(failed)}")
            return {'success': success, 'failed': len(failed)}
            
        except Exception as e:
            logger.error(f"缓冲区刷新失败: {e}")
            return {'error': str(e)}
    
    def get_resume_by_id(self, resume_id: str, use_cache: bool = True) -> Optional[Dict]:
        if use_cache:
            cache_key = self._generate_cache_key('resume', resume_id)
            cached = self.cache.get(cache_key)
            if cached:
                logger.debug(f"缓存命中: resume {resume_id}")
                return cached
        
        try:
            result = self.es.get(index=self.resume_index, id=resume_id)
            resume = {'id': result['_id'], **result['_source']}
            
            if use_cache:
                self.cache.set(cache_key, resume, self.cache_ttl)
            
            return resume
            
        except NotFoundError:
            logger.warning(f"简历不存在: {resume_id}")
            return None
        except Exception as e:
            logger.error(f"获取简历失败: {e}")
            return None
    
    def get_all_resumes(self, page: int = 1, page_size: int = 20, use_cache: bool = True) -> Dict:
        if use_cache:
            cache_key = self._generate_cache_key('all_resumes', page, page_size)
            cached = self.cache.get(cache_key)
            if cached:
                logger.debug(f"缓存命中: all_resumes page {page}")
                return cached
        
        from_ = (page - 1) * page_size
        
        result = self.es.search(
            index=self.resume_index,
            query={'match_all': {}},
            from_=from_,
            size=page_size,
            sort=[{'parsed_at': {'order': 'desc'}}],
            _source_excludes=['raw_text', 'skills_vector']
        )
        
        resumes = []
        for hit in result['hits']['hits']:
            resumes.append({'id': hit['_id'], **hit['_source']})
        
        total = result['hits']['total']['value'] if isinstance(result['hits']['total'], dict) else result['hits']['total']
        
        response = {
            'resumes': resumes,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size
        }
        
        if use_cache:
            self.cache.set(cache_key, response, self.cache_ttl)
        
        return response
    
    def scan_all_resumes(self, query: Dict = None, batch_size: int = 500) -> Generator[Dict, None, None]:
        if query is None:
            query = {'match_all': {}}
        
        for hit in scan(
            self.es,
            query=query,
            index=self.resume_index,
            size=batch_size,
            scroll='5m',
            _source_excludes=['raw_text', 'skills_vector']
        ):
            yield {'id': hit['_id'], **hit['_source']}
    
    def search_candidates(
        self, 
        query_params: Dict, 
        page: int = 1, 
        page_size: int = 20,
        use_cache: bool = True
    ) -> Dict:
        if use_cache:
            cache_key = self._generate_cache_key('search_candidates', page, page_size, **query_params)
            cached = self.cache.get(cache_key)
            if cached:
                logger.debug(f"缓存命中: search_candidates")
                return cached
        
        must_queries = []
        should_queries = []
        filter_queries = []
        
        if 'skills' in query_params and query_params['skills']:
            skills = query_params['skills']
            if isinstance(skills, str):
                skills = [s.strip() for s in skills.split(',')]
            
            for skill in skills:
                should_queries.append({
                    'match': {
                        'skills': {
                            'query': skill,
                            'boost': 3.0
                        }
                    }
                })
                should_queries.append({
                    'nested': {
                        'path': 'experience',
                        'query': {
                            'match': {
                                'experience.description': {
                                    'query': skill,
                                    'boost': 2.0
                                }
                            }
                        }
                    }
                })
        
        if 'experience' in query_params and query_params['experience']:
            filter_queries.append({
                'nested': {
                    'path': 'experience',
                    'query': {
                        'range': {
                            'experience.duration_years': {
                                'gte': float(query_params['experience'])
                            }
                        }
                    }
                }
            })
        
        if 'education' in query_params and query_params['education']:
            filter_queries.append({
                'nested': {
                    'path': 'education',
                    'query': {
                        'term': {
                            'education.degree.keyword': query_params['education']
                        }
                    }
                }
            })
        
        bool_query = {}
        
        if must_queries:
            bool_query['must'] = must_queries
        
        if should_queries:
            bool_query['should'] = should_queries
            bool_query['minimum_should_match'] = 1
        
        if filter_queries:
            bool_query['filter'] = filter_queries
        
        if bool_query:
            query = {'bool': bool_query}
        else:
            query = {'match_all': {}}
        
        from_ = (page - 1) * page_size
        
        result = self.es.search(
            index=self.resume_index,
            query=query,
            from_=from_,
            size=page_size,
            sort=[{'_score': {'order': 'desc'}}],
            _source_excludes=['raw_text', 'skills_vector'],
            explain=False,
            track_scores=True
        )
        
        candidates = []
        for hit in result['hits']['hits']:
            candidates.append({
                'id': hit['_id'],
                'score': hit['_score'],
                **hit['_source']
            })
        
        total = result['hits']['total']['value'] if isinstance(result['hits']['total'], dict) else result['hits']['total']
        
        max_score = result['hits']['max_score'] or 1
        for candidate in candidates:
            candidate['normalized_score'] = round((candidate['score'] / max_score) * 100, 2) if max_score > 0 else 0
        
        response = {
            'candidates': candidates,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'max_score': max_score
        }
        
        if use_cache:
            self.cache.set(cache_key, response, self.cache_ttl)
        
        return response
    
    def index_job(self, job_data: Dict, refresh: bool = False) -> str:
        now = datetime.now()
        job_data['created_at'] = now
        job_data['updated_at'] = now
        job_data['is_active'] = job_data.get('is_active', True)
        
        result = self.es.index(
            index=self.job_index,
            document=job_data,
            refresh=refresh
        )
        
        self.cache.clear()
        logger.debug(f"职位已索引: {result['_id']}")
        return result['_id']
    
    def get_job_by_id(self, job_id: str, use_cache: bool = True) -> Optional[Dict]:
        if use_cache:
            cache_key = self._generate_cache_key('job', job_id)
            cached = self.cache.get(cache_key)
            if cached:
                return cached
        
        try:
            result = self.es.get(index=self.job_index, id=job_id)
            job = {'id': result['_id'], **result['_source']}
            
            if use_cache:
                self.cache.set(cache_key, job, self.cache_ttl)
            
            return job
            
        except NotFoundError:
            return None
        except Exception as e:
            logger.error(f"获取职位失败: {e}")
            return None
    
    def get_all_jobs(self, page: int = 1, page_size: int = 20, active_only: bool = True) -> Dict:
        from_ = (page - 1) * page_size
        
        query = {'match_all': {}}
        if active_only:
            query = {'term': {'is_active': True}}
        
        result = self.es.search(
            index=self.job_index,
            query=query,
            from_=from_,
            size=page_size,
            sort=[{'created_at': {'order': 'desc'}}]
        )
        
        jobs = []
        for hit in result['hits']['hits']:
            jobs.append({'id': hit['_id'], **hit['_source']})
        
        total = result['hits']['total']['value'] if isinstance(result['hits']['total'], dict) else result['hits']['total']
        
        return {
            'jobs': jobs,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size
        }
    
    def search_resumes_for_job(
        self, 
        job_data: Dict, 
        page: int = 1,
        page_size: int = 50,
        use_cache: bool = True
    ) -> Dict:
        if use_cache:
            cache_key = self._generate_cache_key('match_job', job_data.get('id', ''), page, page_size)
            cached = self.cache.get(cache_key)
            if cached:
                logger.debug(f"缓存命中: match_job")
                return cached
        
        must_queries = []
        should_queries = []
        filter_queries = []
        
        if 'skills_required' in job_data and job_data['skills_required']:
            skills = job_data['skills_required']
            if isinstance(skills, str):
                skills = [s.strip() for s in skills.split(',')]
            
            for skill in skills:
                should_queries.append({
                    'match': {
                        'skills': {
                            'query': skill,
                            'boost': 5.0
                        }
                    }
                })
                should_queries.append({
                    'nested': {
                        'path': 'experience',
                        'query': {
                            'match': {
                                'experience.description': {
                                    'query': skill,
                                    'boost': 3.0
                                }
                            }
                        }
                    }
                })
                should_queries.append({
                    'nested': {
                        'path': 'education',
                        'query': {
                            'match': {
                                'education.major': {
                                    'query': skill,
                                    'boost': 1.0
                                }
                            }
                        }
                    }
                })
        
        if 'requirements' in job_data and job_data['requirements']:
            should_queries.append({
                'match': {
                    'skills': {
                        'query': job_data['requirements'],
                        'boost': 2.0
                    }
                }
            })
            should_queries.append({
                'nested': {
                    'path': 'experience',
                    'query': {
                        'match': {
                            'experience.description': {
                                'query': job_data['requirements'],
                                'boost': 1.5
                            }
                        }
                    }
                }
            })
        
        if 'education_required' in job_data and job_data['education_required']:
            degree_order = {
                '高中': 1, '中专': 1, '技校': 1,
                '专科': 2, '大专': 2,
                '本科': 3, '学士': 3,
                '硕士': 4, '研究生': 4,
                '博士': 5, '博士后': 6
            }
            
            required_level = degree_order.get(job_data['education_required'], 0)
            
            if required_level > 0:
                acceptable_degrees = [
                    degree for degree, level in degree_order.items() 
                    if level >= required_level
                ]
                
                filter_queries.append({
                    'nested': {
                        'path': 'education',
                        'query': {
                            'terms': {
                                'education.degree.keyword': acceptable_degrees
                            }
                        }
                    }
                })
        
        bool_query = {}
        
        if filter_queries:
            bool_query['filter'] = filter_queries
        
        if should_queries:
            bool_query['should'] = should_queries
            bool_query['minimum_should_match'] = 1
        
        if not bool_query:
            bool_query = {'match_all': {}}
        else:
            bool_query = {'bool': bool_query}
        
        from_ = (page - 1) * page_size
        
        result = self.es.search(
            index=self.resume_index,
            query=bool_query,
            from_=from_,
            size=page_size,
            sort=[{'_score': {'order': 'desc'}}],
            _source_excludes=['raw_text', 'skills_vector'],
            track_scores=True,
            track_total_hits=True
        )
        
        candidates = []
        max_score = result['hits']['max_score'] or 1
        
        for hit in result['hits']['hits']:
            normalized_score = (hit['_score'] / max_score) * 100 if max_score > 0 else 0
            candidates.append({
                'resume_id': hit['_id'],
                'score': round(normalized_score, 2),
                'raw_score': hit['_score'],
                'name': hit['_source'].get('name'),
                'email': hit['_source'].get('email'),
                'phone': hit['_source'].get('phone'),
                'skills': hit['_source'].get('skills', []),
                'experience': hit['_source'].get('experience', []),
                'education': hit['_source'].get('education', []),
                '_parse_quality': hit['_source'].get('_parse_quality')
            })
        
        total = result['hits']['total']['value'] if isinstance(result['hits']['total'], dict) else result['hits']['total']
        
        response = {
            'candidates': sorted(candidates, key=lambda x: x['score'], reverse=True),
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size,
            'max_score': max_score
        }
        
        if use_cache:
            self.cache.set(cache_key, response, self.cache_ttl)
        
        return response
    
    def get_stats(self) -> Dict:
        try:
            resume_stats = self.es.indices.stats(index=self.resume_index)
            job_stats = self.es.indices.stats(index=self.job_index)
            
            return {
                'resume_index': {
                    'doc_count': resume_stats['indices'][self.resume_index]['total']['docs']['count'],
                    'store_size': resume_stats['indices'][self.resume_index]['total']['store']['size_in_bytes']
                },
                'job_index': {
                    'doc_count': job_stats['indices'][self.job_index]['total']['docs']['count'],
                    'store_size': job_stats['indices'][self.job_index]['total']['store']['size_in_bytes']
                },
                'cache': {
                    'size': len(self.cache.cache),
                    'max_size': self.cache.max_size
                }
            }
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {'error': str(e)}
    
    def _update_stats(self, **kwargs):
        with self._stats_lock:
            for key, value in kwargs.items():
                if key in self._stats:
                    self._stats[key] += value
    
    def _get_stats(self) -> Dict:
        with self._stats_lock:
            return self._stats.copy()
    
    def _execute_with_retries(self, func, *args, **kwargs) -> Any:
        last_exception = None
        
        for attempt in range(self._max_retry_attempts + 1):
            try:
                return func(*args, **kwargs)
            except (ConnectionError, TransportError) as e:
                last_exception = e
                self._update_stats(retry_count=1)
                
                if attempt < self._max_retry_attempts:
                    delay = self._retry_delay * (2 ** attempt) + random.uniform(0, 0.1)
                    logger.warning(f"请求失败 (尝试 {attempt + 1}/{self._max_retry_attempts + 1}), "
                                   f"将在 {delay:.2f} 秒后重试: {e}")
                    time.sleep(delay)
                else:
                    logger.error(f"请求失败，已达最大重试次数: {e}")
        
        raise last_exception
    
    @contextmanager
    def _request_context(self, cache_key: str = None, use_cache: bool = True):
        cache_hit = False
        
        if use_cache and cache_key:
            cached = self.cache.get(cache_key)
            if cached:
                self._update_stats(cache_hits=1)
                yield (True, cached)
                return
        
        self._update_stats(cache_misses=1)
        
        if not self.rate_limiter.try_acquire():
            self._update_stats(rate_limited=1)
            if not self.rate_limiter.acquire(timeout=5.0):
                raise ConnectionError("请求限流超时")
        
        with self.search_limiter.acquire():
            with self.circuit_breaker.execute():
                self._update_stats(total_requests=1)
                yield (False, None)
    
    def execute_search_with_limits(self, search_func, *args, **kwargs) -> Any:
        try:
            return self._execute_with_retries(search_func, *args, **kwargs)
        except Exception as e:
            self._update_stats(errors=1)
            raise
    
    def get_advanced_stats(self) -> Dict:
        es_stats = {}
        try:
            resume_stats = self.es.indices.stats(index=self.resume_index)
            job_stats = self.es.indices.stats(index=self.job_index)
            
            es_stats = {
                'resume_index': {
                    'doc_count': resume_stats['indices'][self.resume_index]['total']['docs']['count'],
                    'store_size_bytes': resume_stats['indices'][self.resume_index]['total']['store']['size_in_bytes']
                },
                'job_index': {
                    'doc_count': job_stats['indices'][self.job_index]['total']['docs']['count'],
                    'store_size_bytes': job_stats['indices'][self.job_index]['total']['store']['size_in_bytes']
                }
            }
        except Exception as e:
            es_stats['error'] = str(e)
        
        client_stats = self._get_stats()
        
        cache_stats = {
            'size': len(self.cache),
            'max_size': self.cache.max_size,
            'hit_rate': round(
                client_stats['cache_hits'] / max(client_stats['cache_hits'] + client_stats['cache_misses'], 1) * 100, 2
            )
        }
        
        circuit_breaker_state = {
            'state': self.circuit_breaker.get_state().value
        }
        
        search_limiter_stats = self.search_limiter.get_stats()
        
        return {
            'elasticsearch': es_stats,
            'client': client_stats,
            'cache': cache_stats,
            'circuit_breaker': circuit_breaker_state,
            'search_limiter': search_limiter_stats,
            'timestamp': datetime.now().isoformat()
        }
    
    def start_batch_processing(self):
        if self._batch_processor is None:
            self._batch_processor = BatchProcessor(
                batch_size=self._max_buffer_size,
                flush_interval=1.0,
                max_queue_size=10000
            )
            self._batch_processor.start(self._batch_flush_callback)
            logger.info("异步批处理已启动")
    
    def stop_batch_processing(self):
        if self._batch_processor:
            self._batch_processor.stop()
            self._batch_processor = None
            logger.info("异步批处理已停止")
    
    def _batch_flush_callback(self, batch: List[Dict]):
        try:
            success, failed = bulk(
                self.es,
                batch,
                refresh=True,
                stats_only=False,
                raise_on_error=False
            )
            
            self.cache.clear()
            logger.info(f"异步批处理刷新完成: 成功 {success}, 失败 {len(failed)}")
            
        except Exception as e:
            logger.error(f"异步批处理刷新失败: {e}")
    
    def add_to_async_batch(self, resume_data: Dict) -> bool:
        if self._batch_processor is None:
            self.start_batch_processing()
        
        try:
            if 'parsed_at' in resume_data and isinstance(resume_data['parsed_at'], str):
                resume_data['parsed_at'] = datetime.fromisoformat(resume_data['parsed_at'])
            
            resume_data['updated_at'] = datetime.now()
            if 'created_at' not in resume_data:
                resume_data['created_at'] = datetime.now()
            
            if 'skills' in resume_data:
                resume_data['skills_vector'] = self._create_skill_vector(resume_data['skills'])
            
            action = {
                '_op_type': 'index',
                '_index': self.resume_index,
                '_source': resume_data
            }
            
            return self._batch_processor.add(action)
            
        except Exception as e:
            logger.error(f"添加到异步批处理队列失败: {e}")
            return False
    
    def get_health_status(self) -> Dict:
        status = {
            'healthy': True,
            'checks': {},
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            health = self.es.cluster.health()
            status['checks']['cluster'] = {
                'status': health['status'],
                'number_of_nodes': health['number_of_nodes'],
                'number_of_data_nodes': health['number_of_data_nodes']
            }
            if health['status'] != 'green':
                status['healthy'] = False
        except Exception as e:
            status['checks']['cluster'] = {'error': str(e)}
            status['healthy'] = False
        
        try:
            resume_exists = self.es.indices.exists(index=self.resume_index)
            job_exists = self.es.indices.exists(index=self.job_index)
            status['checks']['indices'] = {
                'resumes_index_exists': resume_exists,
                'jobs_index_exists': job_exists
            }
            if not resume_exists or not job_exists:
                status['healthy'] = False
        except Exception as e:
            status['checks']['indices'] = {'error': str(e)}
            status['healthy'] = False
        
        cb_state = self.circuit_breaker.get_state()
        status['checks']['circuit_breaker'] = {
            'state': cb_state.value,
            'ok': cb_state == CircuitState.CLOSED
        }
        if cb_state != CircuitState.CLOSED:
            status['healthy'] = False
        
        limiter_stats = self.search_limiter.get_stats()
        status['checks']['concurrent_limiter'] = limiter_stats
        status['checks']['concurrent_limiter']['ok'] = limiter_stats['active_count'] < limiter_stats['max_concurrent']
        
        return status
    
    def clear_cache(self):
        self.cache.clear()
        logger.info("缓存已清除")
    
    def close(self):
        self.stop_batch_processing()
        self.flush_bulk_buffer()
        self.es.close()
        logger.info("Elasticsearch 客户端已关闭")
