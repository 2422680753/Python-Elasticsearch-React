from elasticsearch import Elasticsearch
from elasticsearch.exceptions import RequestError
import os
from datetime import datetime

class ElasticsearchClient:
    def __init__(self):
        es_host = os.getenv('ES_HOST', 'localhost')
        es_port = os.getenv('ES_PORT', '9200')
        es_user = os.getenv('ES_USER', '')
        es_password = os.getenv('ES_PASSWORD', '')
        
        if es_user and es_password:
            self.es = Elasticsearch(
                [f'http://{es_host}:{es_port}'],
                http_auth=(es_user, es_password)
            )
        else:
            self.es = Elasticsearch([f'http://{es_host}:{es_port}'])
        
        self.resume_index = 'resumes'
        self.job_index = 'jobs'
    
    def create_indices(self):
        resume_mapping = {
            'mappings': {
                'properties': {
                    'name': {'type': 'text'},
                    'email': {'type': 'keyword'},
                    'phone': {'type': 'keyword'},
                    'skills': {'type': 'text', 'analyzer': 'standard'},
                    'education': {
                        'type': 'nested',
                        'properties': {
                            'school': {'type': 'text'},
                            'degree': {'type': 'keyword'},
                            'major': {'type': 'text'},
                            'period': {'type': 'text'}
                        }
                    },
                    'experience': {
                        'type': 'nested',
                        'properties': {
                            'company': {'type': 'text'},
                            'position': {'type': 'text'},
                            'period': {'type': 'text'},
                            'description': {'type': 'text'}
                        }
                    },
                    'raw_text': {'type': 'text'},
                    'parsed_at': {'type': 'date'}
                }
            }
        }
        
        job_mapping = {
            'mappings': {
                'properties': {
                    'title': {'type': 'text'},
                    'company': {'type': 'text'},
                    'location': {'type': 'text'},
                    'salary': {'type': 'text'},
                    'description': {'type': 'text'},
                    'requirements': {'type': 'text'},
                    'skills_required': {'type': 'text', 'analyzer': 'standard'},
                    'experience_required': {'type': 'text'},
                    'education_required': {'type': 'keyword'},
                    'created_at': {'type': 'date'},
                    'updated_at': {'type': 'date'}
                }
            }
        }
        
        try:
            if not self.es.indices.exists(index=self.resume_index):
                self.es.indices.create(index=self.resume_index, body=resume_mapping)
                print(f"索引 '{self.resume_index}' 创建成功")
            else:
                print(f"索引 '{self.resume_index}' 已存在")
        except RequestError as e:
            print(f"创建简历索引时出错: {e}")
        
        try:
            if not self.es.indices.exists(index=self.job_index):
                self.es.indices.create(index=self.job_index, body=job_mapping)
                print(f"索引 '{self.job_index}' 创建成功")
            else:
                print(f"索引 '{self.job_index}' 已存在")
        except RequestError as e:
            print(f"创建职位索引时出错: {e}")
    
    def index_resume(self, resume_data):
        if 'parsed_at' in resume_data:
            resume_data['parsed_at'] = datetime.fromisoformat(resume_data['parsed_at'])
        
        result = self.es.index(
            index=self.resume_index,
            document=resume_data
        )
        return result['_id']
    
    def get_resume_by_id(self, resume_id):
        try:
            result = self.es.get(index=self.resume_index, id=resume_id)
            return {'id': result['_id'], **result['_source']}
        except Exception:
            return None
    
    def get_all_resumes(self, size=100):
        result = self.es.search(
            index=self.resume_index,
            query={'match_all': {}},
            size=size
        )
        resumes = []
        for hit in result['hits']['hits']:
            resumes.append({'id': hit['_id'], **hit['_source']})
        return resumes
    
    def search_candidates(self, query_params, size=50):
        must_queries = []
        
        if 'skills' in query_params and query_params['skills']:
            skills = query_params['skills']
            if isinstance(skills, list):
                for skill in skills:
                    must_queries.append({'match': {'skills': skill}})
            else:
                must_queries.append({'match': {'skills': skills}})
        
        if 'experience' in query_params and query_params['experience']:
            must_queries.append({'match': {'experience.description': query_params['experience']}})
        
        if 'education' in query_params and query_params['education']:
            must_queries.append({'match': {'education.degree': query_params['education']}})
        
        if must_queries:
            query = {'bool': {'must': must_queries}}
        else:
            query = {'match_all': {}}
        
        result = self.es.search(
            index=self.resume_index,
            query=query,
            size=size
        )
        
        candidates = []
        for hit in result['hits']['hits']:
            candidates.append({
                'id': hit['_id'],
                'score': hit['_score'],
                **hit['_source']
            })
        
        return candidates
    
    def index_job(self, job_data):
        now = datetime.now()
        job_data['created_at'] = now
        job_data['updated_at'] = now
        
        result = self.es.index(
            index=self.job_index,
            document=job_data
        )
        return result['_id']
    
    def get_job_by_id(self, job_id):
        try:
            result = self.es.get(index=self.job_index, id=job_id)
            return {'id': result['_id'], **result['_source']}
        except Exception:
            return None
    
    def get_all_jobs(self, size=100):
        result = self.es.search(
            index=self.job_index,
            query={'match_all': {}},
            size=size
        )
        jobs = []
        for hit in result['hits']['hits']:
            jobs.append({'id': hit['_id'], **hit['_source']})
        return jobs
    
    def search_resumes_for_job(self, job_data, size=50):
        must_queries = []
        should_queries = []
        
        if 'skills_required' in job_data and job_data['skills_required']:
            skills = job_data['skills_required']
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
                    'match': {
                        'experience.description': {
                            'query': skill,
                            'boost': 2.0
                        }
                    }
                })
        
        if 'requirements' in job_data and job_data['requirements']:
            should_queries.append({
                'match': {
                    'skills': {
                        'query': job_data['requirements'],
                        'boost': 1.5
                    }
                }
            })
            should_queries.append({
                'match': {
                    'experience.description': {
                        'query': job_data['requirements'],
                        'boost': 1.0
                    }
                }
            })
        
        if 'education_required' in job_data and job_data['education_required']:
            must_queries.append({
                'match': {
                    'education.degree': job_data['education_required']
                }
            })
        
        query = {}
        if must_queries:
            query['bool'] = {'must': must_queries}
            if should_queries:
                query['bool']['should'] = should_queries
                query['bool']['minimum_should_match'] = 1
        elif should_queries:
            query['bool'] = {
                'should': should_queries,
                'minimum_should_match': 1
            }
        else:
            query = {'match_all': {}}
        
        result = self.es.search(
            index=self.resume_index,
            query=query,
            size=size
        )
        
        candidates = []
        max_score = result['hits']['max_score'] if result['hits']['max_score'] else 1
        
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
                'education': hit['_source'].get('education', [])
            })
        
        return sorted(candidates, key=lambda x: x['score'], reverse=True)
