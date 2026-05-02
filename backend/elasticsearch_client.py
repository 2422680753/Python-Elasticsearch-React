from elasticsearch import Elasticsearch
from elasticsearch.exceptions import RequestError, NotFoundError
from elasticsearch.helpers import bulk, scan
import os
import time
import hashlib
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple, Generator
from functools import lru_cache
from dataclasses import dataclass, field
from collections import OrderedDict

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

class ElasticsearchClient:
    def __init__(self, max_retries: int = 3, timeout: int = 30):
        es_host = os.getenv('ES_HOST', 'localhost')
        es_port = os.getenv('ES_PORT', '9200')
        es_user = os.getenv('ES_USER', '')
        es_password = os.getenv('ES_PASSWORD', '')
        
        es_nodes = os.getenv('ES_NODES', '')
        if es_nodes:
            hosts = [node.strip() for node in es_nodes.split(',')]
        else:
            hosts = [f'http://{es_host}:{es_port}']
        
        es_config = {
            'hosts': hosts,
            'timeout': timeout,
            'max_retries': max_retries,
            'retry_on_timeout': True,
            'sniff_on_start': True,
            'sniff_on_connection_fail': True,
            'sniffer_timeout': 60,
        }
        
        if es_user and es_password:
            es_config['http_auth'] = (es_user, es_password)
        
        self.es = Elasticsearch(**es_config)
        
        self.resume_index = 'resumes'
        self.job_index = 'jobs'
        
        self.cache = LRUCache(max_size=1000)
        self.cache_ttl = int(os.getenv('ES_CACHE_TTL', '60'))
        
        self._bulk_buffer: List[Dict] = []
        self._max_buffer_size = int(os.getenv('ES_BULK_SIZE', '100'))
        
        logger.info(f"Elasticsearch 客户端初始化成功，连接到: {hosts}")
    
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
    
    def clear_cache(self):
        self.cache.clear()
        logger.info("缓存已清除")
    
    def close(self):
        self.flush_bulk_buffer()
        self.es.close()
        logger.info("Elasticsearch 客户端已关闭")
