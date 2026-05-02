from flask import Flask, request, jsonify
from flask_cors import CORS
from resume_parser import ResumeParser
from elasticsearch_client import ElasticsearchClient
from job_matcher import JobMatcher
from interview_invitation import InterviewInvitation
import os

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

es_client = ElasticsearchClient()
resume_parser = ResumeParser()
job_matcher = JobMatcher(es_client)
interview_invitation = InterviewInvitation()

@app.route('/api/upload-resume', methods=['POST'])
def upload_resume():
    if 'resume' not in request.files:
        return jsonify({'error': '没有上传文件'}), 400
    
    file = request.files['resume']
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    if file:
        filename = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(filename)
        
        try:
            parsed_data = resume_parser.parse_resume(filename)
            
            doc_id = es_client.index_resume(parsed_data)
            
            return jsonify({
                'message': '简历上传并解析成功',
                'resume_id': doc_id,
                'parsed_data': parsed_data
            }), 200
        except Exception as e:
            return jsonify({'error': f'简历解析失败: {str(e)}'}), 500

@app.route('/api/resumes', methods=['GET'])
def get_all_resumes():
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        
        page_size = min(max(page_size, 1), 100)
        page = max(page, 1)
        
        result = es_client.get_all_resumes(page, page_size)
        
        return jsonify({
            'resumes': result['resumes'],
            'total': result['total'],
            'page': result['page'],
            'page_size': result['page_size'],
            'total_pages': result['total_pages']
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/resumes/<resume_id>', methods=['GET'])
def get_resume(resume_id):
    try:
        resume = es_client.get_resume_by_id(resume_id)
        if resume:
            return jsonify({'resume': resume}), 200
        else:
            return jsonify({'error': '简历不存在'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs', methods=['POST'])
def create_job():
    try:
        job_data = request.json
        job_id = es_client.index_job(job_data)
        return jsonify({
            'message': '职位创建成功',
            'job_id': job_id
        }), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs', methods=['GET'])
def get_all_jobs():
    try:
        jobs = es_client.get_all_jobs()
        return jsonify({'jobs': jobs}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs/<job_id>/match-candidates', methods=['GET'])
def match_candidates(job_id):
    try:
        top_n = request.args.get('top_n', 10, type=int)
        matches = job_matcher.match_candidates_for_job(job_id, top_n)
        return jsonify({'matches': matches}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/send-interview-invitation', methods=['POST'])
def send_interview_invitation():
    try:
        data = request.json
        candidate_email = data.get('candidate_email')
        candidate_name = data.get('candidate_name')
        job_title = data.get('job_title')
        interview_time = data.get('interview_time')
        interview_location = data.get('interview_location', '线上')
        
        result = interview_invitation.send_invitation(
            candidate_email,
            candidate_name,
            job_title,
            interview_time,
            interview_location
        )
        
        return jsonify({'message': '面试邀请发送成功', 'result': result}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/search-candidates', methods=['GET'])
def search_candidates():
    try:
        keyword = request.args.get('keyword', '')
        skills = request.args.get('skills', '')
        experience = request.args.get('experience', '')
        education = request.args.get('education', '')
        
        query = {}
        if keyword:
            query['keyword'] = keyword
        if skills:
            query['skills'] = skills.split(',')
        if experience:
            query['experience'] = experience
        if education:
            query['education'] = education
        
        candidates = es_client.search_candidates(query)
        return jsonify({
            'candidates': candidates,
            'total': len(candidates)
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    try:
        status = es_client.get_health_status()
        return jsonify(status), 200
    except Exception as e:
        return jsonify({
            'healthy': False,
            'error': str(e),
            'timestamp': str(__import__('datetime').datetime.now())
        }), 503

@app.route('/api/stats', methods=['GET'])
def get_stats():
    try:
        stats = es_client.get_advanced_stats()
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cache/clear', methods=['POST'])
def clear_cache():
    try:
        es_client.clear_cache()
        return jsonify({'message': '缓存已清除'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/ping', methods=['GET'])
def ping():
    return jsonify({
        'status': 'ok',
        'timestamp': str(__import__('datetime').datetime.now())
    }), 200

if __name__ == '__main__':
    es_client.create_indices()
    app.run(debug=True, host='0.0.0.0', port=5000)
