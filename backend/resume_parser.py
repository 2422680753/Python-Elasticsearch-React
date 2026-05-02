import re
import os
from datetime import datetime

try:
    import spacy
    from spacy.tokens import Span
    HAS_SPACY = True
except ImportError:
    HAS_SPACY = False
    print("警告: spaCy未安装，将使用基础解析模式")

try:
    import PyPDF2
    HAS_PYPDF2 = True
except ImportError:
    HAS_PYPDF2 = False

try:
    from docx import Document
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

class ResumeParser:
    def __init__(self):
        self.nlp = None
        if HAS_SPACY:
            try:
                self.nlp = spacy.load('en_core_web_sm')
            except:
                print("警告: 无法加载spaCy模型，将使用基础解析模式")
        
        self.skill_keywords = [
            'python', 'java', 'javascript', 'js', 'typescript', 'ts', 'c++', 'c#', 'go', 'golang',
            'rust', 'php', 'ruby', 'swift', 'kotlin', 'scala', 'r', 'matlab', 'sql',
            'react', 'vue', 'angular', 'nodejs', 'node.js', 'express', 'django', 'flask',
            'spring', 'springboot', 'spring boot', 'laravel', 'rails', 'nextjs', 'next.js',
            'mongodb', 'mysql', 'postgresql', 'oracle', 'redis', 'elasticsearch', 'es',
            'docker', 'kubernetes', 'k8s', 'aws', 'azure', 'gcp', 'linux', 'unix',
            'git', 'github', 'gitlab', 'jenkins', 'ci/cd', 'devops', 'agile', 'scrum',
            '机器学习', '深度学习', '人工智能', 'ai', 'ml', 'nlp', '计算机视觉', 'cv',
            '数据分析', '数据挖掘', '大数据', 'hadoop', 'spark', 'kafka',
            '前端开发', '后端开发', '全栈开发', 'web开发', '移动开发', 'ios', 'android',
            'restful', 'api', '微服务', '架构设计', '系统设计', '算法', '数据结构',
            'html', 'css', 'sass', 'less', 'bootstrap', 'tailwind', 'jquery',
            'redux', 'vuex', 'mobx', 'webpack', 'vite', 'npm', 'yarn', 'pnpm',
            '测试', '自动化测试', '单元测试', '集成测试', 'selenium', 'jest', 'pytest',
            '安全', '网络安全', '信息安全', 'penetration testing', '渗透测试',
            '项目管理', '产品经理', '产品设计', 'ui', 'ux', '用户体验', '交互设计',
            '中文', '英语', '日语', '韩语', '法语', '德语', '西班牙语'
        ]
        
        self.education_keywords = [
            '大学', '学院', '学校', 'university', 'college', 'school', 'institute',
            '本科', '专科', '硕士', '博士', '研究生', 'bachelor', 'master', 'phd', 'doctor',
            '学士', '学位', 'degree', 'diploma', '毕业', 'graduate', 'graduated',
            '计算机', '软件', '电子', '通信', '机械', '土木', '工程', 'engineering',
            'science', 'arts', 'business', '管理', '经济', 'finance', '数学', '物理', '化学'
        ]
        
        self.experience_keywords = [
            '工作经验', '工作经历', 'experience', 'employment', 'career', 'professional',
            '公司', '企业', 'company', 'enterprise', 'corporation', 'firm',
            '职位', '岗位', 'title', 'position', 'role',
            '项目', 'project', 'program',
            '负责', '负责过', '参与', '参与过', 'develop', 'developed', 'design', 'designed',
            'implement', 'implemented', 'manage', 'managed', 'lead', 'led',
            '年', '月', '至今', 'present', 'current', 'now', 'from', 'to'
        ]
    
    def extract_text_from_file(self, file_path):
        ext = os.path.splitext(file_path)[1].lower()
        
        if ext == '.pdf' and HAS_PYPDF2:
            return self._extract_from_pdf(file_path)
        elif ext == '.docx' and HAS_DOCX:
            return self._extract_from_docx(file_path)
        elif ext == '.txt':
            return self._extract_from_txt(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {ext}")
    
    def _extract_from_pdf(self, file_path):
        text = ""
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                text += page.extract_text() + "\n"
        return text
    
    def _extract_from_docx(self, file_path):
        doc = Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs])
    
    def _extract_from_txt(self, file_path):
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            return file.read()
    
    def extract_name(self, text):
        lines = text.split('\n')
        for line in lines[:5]:
            line = line.strip()
            if line and len(line) < 20:
                if re.match(r'^[\u4e00-\u9fa5]{2,4}$', line):
                    return line
                if re.match(r'^[A-Z][a-z]+\s+[A-Z][a-z]+$', line):
                    return line
        
        if self.nlp:
            doc = self.nlp(text[:500])
            for ent in doc.ents:
                if ent.label_ == 'PERSON':
                    return ent.text
        
        return None
    
    def extract_email(self, text):
        email_pattern = r'[\w\.-]+@[\w\.-]+\.\w+'
        matches = re.findall(email_pattern, text)
        return matches[0] if matches else None
    
    def extract_phone(self, text):
        phone_patterns = [
            r'1[3-9]\d{9}',
            r'\+?86\s*1[3-9]\d{9}',
            r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        ]
        for pattern in phone_patterns:
            matches = re.findall(pattern, text)
            if matches:
                return matches[0]
        return None
    
    def extract_skills(self, text):
        skills = []
        text_lower = text.lower()
        
        for skill in self.skill_keywords:
            if skill.lower() in text_lower:
                if skill not in skills:
                    skills.append(skill)
        
        skill_sections = self._extract_section(text, ['技能', 'skills', '技术', '专业技能', '掌握技能'])
        if skill_sections:
            for section in skill_sections:
                lines = section.split('\n')
                for line in lines:
                    line = line.strip()
                    if line and len(line) > 0:
                        for skill in self.skill_keywords:
                            if skill.lower() in line.lower() and skill not in skills:
                                skills.append(skill)
        
        return list(set(skills))
    
    def extract_education(self, text):
        education_info = []
        
        edu_sections = self._extract_section(text, ['教育', 'education', '学历', '教育背景', '学习经历'])
        
        if edu_sections:
            for section in edu_sections:
                lines = section.split('\n')
                current_edu = {}
                for line in lines:
                    line = line.strip()
                    if not line:
                        if current_edu:
                            education_info.append(current_edu)
                            current_edu = {}
                        continue
                    
                    for keyword in self.education_keywords:
                        if keyword.lower() in line.lower():
                            if 'school' in current_edu:
                                current_edu['school'] += ' ' + line
                            else:
                                current_edu['school'] = line
                            break
                    
                    degree_pattern = r'(本科|专科|硕士|博士|研究生|学士|bachelor|master|phd|doctor)'
                    degree_matches = re.findall(degree_pattern, line, re.IGNORECASE)
                    if degree_matches:
                        current_edu['degree'] = degree_matches[0]
                    
                    major_pattern = r'(计算机|软件|电子|通信|机械|土木|工程|管理|经济|金融|数学|物理|化学|语言|文学)'
                    major_matches = re.findall(major_pattern, line)
                    if major_matches and 'major' not in current_edu:
                        current_edu['major'] = line
                    
                    year_pattern = r'(\d{4})\s*[-~至]\s*(\d{4}|至今|现在|present|current)'
                    year_matches = re.findall(year_pattern, line)
                    if year_matches:
                        current_edu['period'] = f"{year_matches[0][0]} - {year_matches[0][1]}"
                
                if current_edu:
                    education_info.append(current_edu)
        
        if not education_info:
            for keyword in self.education_keywords:
                if keyword.lower() in text.lower():
                    sentences = re.split(r'[。！？\n]', text)
                    for sentence in sentences:
                        if keyword.lower() in sentence.lower():
                            education_info.append({'description': sentence.strip()})
                            break
        
        return education_info
    
    def extract_experience(self, text):
        experience_info = []
        
        exp_sections = self._extract_section(text, ['工作', 'experience', 'employment', '职业经历', '工作经历', '项目经验'])
        
        if exp_sections:
            for section in exp_sections:
                lines = section.split('\n')
                current_exp = {}
                for line in lines:
                    line = line.strip()
                    if not line:
                        if current_exp:
                            experience_info.append(current_exp)
                            current_exp = {}
                        continue
                    
                    company_pattern = r'(公司|企业|集团|有限责任|股份|科技|信息|网络|软件|技术|service|inc|corp|ltd|co\.|company)'
                    if re.search(company_pattern, line, re.IGNORECASE):
                        current_exp['company'] = line
                    
                    title_pattern = r'(工程师|经理|主管|专员|总监|分析师|设计师|开发|测试|运维|产品|engineer|manager|developer|designer|analyst|lead|senior|junior)'
                    if re.search(title_pattern, line, re.IGNORECASE):
                        current_exp['position'] = line
                    
                    year_pattern = r'(\d{4})\s*[-~至]\s*(\d{4}|至今|现在|present|current)'
                    year_matches = re.findall(year_pattern, line)
                    if year_matches:
                        current_exp['period'] = f"{year_matches[0][0]} - {year_matches[0][1]}"
                    
                    if 'description' not in current_exp:
                        current_exp['description'] = line
                    else:
                        current_exp['description'] += ' ' + line
                
                if current_exp:
                    experience_info.append(current_exp)
        
        return experience_info
    
    def _extract_section(self, text, section_keywords):
        sections = []
        lines = text.split('\n')
        
        section_start = -1
        in_section = False
        
        for i, line in enumerate(lines):
            line_lower = line.strip().lower()
            
            for keyword in section_keywords:
                if keyword.lower() in line_lower:
                    if in_section and section_start >= 0:
                        sections.append('\n'.join(lines[section_start:i]))
                    section_start = i + 1
                    in_section = True
                    break
            
            if in_section and i > section_start:
                if line.strip() and len(line.strip()) < 30:
                    next_line = lines[i+1] if i+1 < len(lines) else ""
                    if not any(keyword.lower() in line_lower for keyword in section_keywords):
                        if not re.search(r'[:：]', line):
                            sections.append('\n'.join(lines[section_start:i]))
                            in_section = False
                            section_start = -1
        
        if in_section and section_start >= 0:
            sections.append('\n'.join(lines[section_start:]))
        
        return sections
    
    def parse_resume(self, file_path):
        text = self.extract_text_from_file(file_path)
        
        parsed_data = {
            'name': self.extract_name(text),
            'email': self.extract_email(text),
            'phone': self.extract_phone(text),
            'skills': self.extract_skills(text),
            'education': self.extract_education(text),
            'experience': self.extract_experience(text),
            'raw_text': text,
            'parsed_at': datetime.now().isoformat()
        }
        
        return parsed_data
