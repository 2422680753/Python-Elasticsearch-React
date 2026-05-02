from collections import defaultdict

class JobMatcher:
    def __init__(self, es_client):
        self.es_client = es_client
    
    def calculate_skill_match_score(self, resume_skills, job_skills):
        if not job_skills or not resume_skills:
            return 0
        
        job_skills_lower = [s.lower().strip() for s in job_skills]
        resume_skills_lower = [s.lower().strip() for s in resume_skills]
        
        matched_skills = []
        for job_skill in job_skills_lower:
            for resume_skill in resume_skills_lower:
                if job_skill in resume_skill or resume_skill in job_skill:
                    matched_skills.append(job_skill)
                    break
        
        unique_matched = list(set(matched_skills))
        match_ratio = len(unique_matched) / len(job_skills_lower) if job_skills_lower else 0
        
        return match_ratio * 100
    
    def calculate_experience_match_score(self, resume_experience, job_requirements):
        if not job_requirements or not resume_experience:
            return 0
        
        score = 0
        job_keywords = set()
        
        if isinstance(job_requirements, str):
            job_keywords = set(word.lower() for word in job_requirements.split())
        elif isinstance(job_requirements, list):
            for req in job_requirements:
                if isinstance(req, str):
                    job_keywords.update(word.lower() for word in req.split())
        
        total_keywords = len(job_keywords)
        if total_keywords == 0:
            return 0
        
        matched_keywords = set()
        for exp in resume_experience:
            description = exp.get('description', '')
            if isinstance(description, str):
                desc_words = set(word.lower() for word in description.split())
                matched_keywords.update(job_keywords.intersection(desc_words))
            
            position = exp.get('position', '')
            if isinstance(position, str):
                pos_words = set(word.lower() for word in position.split())
                matched_keywords.update(job_keywords.intersection(pos_words))
        
        match_ratio = len(matched_keywords) / total_keywords
        return match_ratio * 100
    
    def calculate_education_match_score(self, resume_education, job_education_req):
        if not job_education_req:
            return 100
        
        if not resume_education:
            return 0
        
        education_levels = {
            '专科': 1,
            '大专': 1,
            'college': 1,
            'associate': 1,
            '本科': 2,
            '学士': 2,
            'bachelor': 2,
            '硕士': 3,
            '研究生': 3,
            'master': 3,
            '博士': 4,
            'phd': 4,
            'doctor': 4
        }
        
        job_req_lower = job_education_req.lower()
        job_level = 0
        for level_name, level_value in education_levels.items():
            if level_name in job_req_lower:
                job_level = max(job_level, level_value)
        
        if job_level == 0:
            return 50
        
        max_resume_level = 0
        for edu in resume_education:
            degree = edu.get('degree', '').lower()
            for level_name, level_value in education_levels.items():
                if level_name in degree:
                    max_resume_level = max(max_resume_level, level_value)
                    break
        
        if max_resume_level >= job_level:
            return 100
        elif max_resume_level == job_level - 1:
            return 60
        else:
            return 0
    
    def calculate_overall_score(self, skill_score, experience_score, education_score, 
                                  skill_weight=0.5, experience_weight=0.35, education_weight=0.15):
        total_weight = skill_weight + experience_weight + education_weight
        
        overall_score = (
            skill_score * skill_weight +
            experience_score * experience_weight +
            education_score * education_weight
        ) / total_weight
        
        return round(overall_score, 2)
    
    def match_candidates_for_job(self, job_id, top_n=10):
        job = self.es_client.get_job_by_id(job_id)
        if not job:
            raise ValueError(f"职位不存在: {job_id}")
        
        candidates = self.es_client.search_resumes_for_job(job, size=100)
        
        job_skills = []
        if 'skills_required' in job:
            skills = job['skills_required']
            if isinstance(skills, str):
                job_skills = [s.strip() for s in skills.split(',')]
            elif isinstance(skills, list):
                job_skills = skills
        
        job_requirements = job.get('requirements', '')
        job_education = job.get('education_required', '')
        
        enhanced_candidates = []
        for candidate in candidates:
            skill_score = self.calculate_skill_match_score(
                candidate.get('skills', []),
                job_skills
            )
            
            experience_score = self.calculate_experience_match_score(
                candidate.get('experience', []),
                job_requirements
            )
            
            education_score = self.calculate_education_match_score(
                candidate.get('education', []),
                job_education
            )
            
            es_based_score = candidate.get('score', 0)
            
            calculated_score = self.calculate_overall_score(
                skill_score,
                experience_score,
                education_score
            )
            
            final_score = round((es_based_score * 0.6 + calculated_score * 0.4), 2)
            
            enhanced_candidates.append({
                **candidate,
                'detailed_scores': {
                    'skill_match': round(skill_score, 2),
                    'experience_match': round(experience_score, 2),
                    'education_match': round(education_score, 2),
                    'calculated_overall': calculated_score,
                    'elasticsearch_score': round(es_based_score, 2)
                },
                'final_score': final_score
            })
        
        sorted_candidates = sorted(
            enhanced_candidates,
            key=lambda x: x['final_score'],
            reverse=True
        )
        
        return sorted_candidates[:top_n]
    
    def recommend_jobs_for_candidate(self, resume_id, top_n=10):
        resume = self.es_client.get_resume_by_id(resume_id)
        if not resume:
            raise ValueError(f"简历不存在: {resume_id}")
        
        jobs = self.es_client.get_all_jobs(size=100)
        
        resume_skills = resume.get('skills', [])
        resume_experience = resume.get('experience', [])
        resume_education = resume.get('education', [])
        
        matched_jobs = []
        for job in jobs:
            job_skills = []
            if 'skills_required' in job:
                skills = job['skills_required']
                if isinstance(skills, str):
                    job_skills = [s.strip() for s in skills.split(',')]
                elif isinstance(skills, list):
                    job_skills = skills
            
            job_requirements = job.get('requirements', '')
            job_education = job.get('education_required', '')
            
            skill_score = self.calculate_skill_match_score(resume_skills, job_skills)
            experience_score = self.calculate_experience_match_score(resume_experience, job_requirements)
            education_score = self.calculate_education_match_score(resume_education, job_education)
            
            overall_score = self.calculate_overall_score(
                skill_score,
                experience_score,
                education_score
            )
            
            matched_jobs.append({
                'job_id': job.get('id'),
                'title': job.get('title'),
                'company': job.get('company'),
                'location': job.get('location'),
                'salary': job.get('salary'),
                'description': job.get('description'),
                'match_score': overall_score,
                'detailed_scores': {
                    'skill_match': round(skill_score, 2),
                    'experience_match': round(experience_score, 2),
                    'education_match': round(education_score, 2)
                }
            })
        
        sorted_jobs = sorted(
            matched_jobs,
            key=lambda x: x['match_score'],
            reverse=True
        )
        
        return sorted_jobs[:top_n]
