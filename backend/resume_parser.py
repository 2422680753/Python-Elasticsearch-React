import re
import os
import json
import logging
import io
import base64
from datetime import datetime
from collections import defaultdict
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum

try:
    import spacy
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

try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import pytesseract
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False

try:
    import fitz
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False

try:
    import qrcode
    import pyzbar.pyzbar as pyzbar
    HAS_QR = True
except ImportError:
    HAS_QR = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TableType(Enum):
    HEADER = "header"
    CONTENT = "content"
    SKILLS = "skills"
    EXPERIENCE = "experience"
    EDUCATION = "education"
    PROJECTS = "projects"


@dataclass
class ParsedTable:
    table_type: TableType
    rows: List[List[str]]
    extracted_data: Dict[str, Any]


@dataclass
class ParsedImage:
    text: str
    has_qr: bool
    qr_data: Optional[str]
    ocr_used: bool


class AdvancedResumeParser:
    def __init__(self):
        self.nlp = None
        if HAS_SPACY:
            try:
                self.nlp = spacy.load('en_core_web_sm')
                logger.info("spaCy模型加载成功")
            except Exception as e:
                logger.warning(f"无法加载spaCy模型: {e}，将使用基础解析模式")
        
        self._init_keywords()
        self._init_patterns()
        self._init_table_patterns()
        
        self.parse_stats = {
            'total_parsed': 0,
            'successful': 0,
            'failed': 0,
            'partial_success': 0,
            'tables_processed': 0,
            'ocr_used': 0,
            'qr_found': 0
        }
    
    def _init_keywords(self):
        self.skill_keywords = [
            'python', 'java', 'javascript', 'js', 'typescript', 'ts', 'c++', 'c#', 'go', 'golang',
            'rust', 'php', 'ruby', 'swift', 'kotlin', 'scala', 'r', 'matlab', 'sql', 'mysql',
            'react', 'react.js', 'reactjs', 'vue', 'vue.js', 'vuejs', 'angular', 'angularjs',
            'nodejs', 'node.js', 'express', 'koa', 'nextjs', 'next.js', 'nuxt', 'nuxt.js',
            'django', 'flask', 'fastapi', 'tornado', 'sanic', 'spring', 'springboot', 'spring boot',
            'springmvc', 'spring mvc', 'mybatis', 'hibernate', 'jpa',
            'laravel', 'rails', 'ruby on rails', 'asp.net', 'asp.net core',
            'mongodb', 'nosql', 'postgresql', 'postgres', 'oracle', 'sql server', 'mssql',
            'redis', 'memcached', 'elasticsearch', 'es', 'solr',
            'docker', 'container', 'kubernetes', 'k8s', 'docker-compose', 'swarm',
            'aws', 'amazon web services', 'ec2', 's3', 'lambda', 'rds', 'cloudfront',
            'azure', 'microsoft azure', 'gcp', 'google cloud', 'aliyun', '阿里云',
            'linux', 'unix', 'ubuntu', 'centos', 'debian', 'shell', 'bash', 'powershell',
            'git', 'github', 'gitlab', 'bitbucket', 'svn', 'version control',
            'jenkins', 'gitlab ci', 'github actions', 'travis', 'circleci', 'ci/cd', 'devops',
            'nginx', 'apache', 'tomcat', 'jboss', 'weblogic', '微服务', 'microservice',
            'restful', 'rest api', 'graphql', 'grpc', 'soap', 'rpc',
            'agile', 'scrum', 'kanban', 'tdd', 'bdd', '敏捷开发',
            '机器学习', 'machine learning', 'ml', '深度学习', 'deep learning', 'dl',
            '人工智能', 'artificial intelligence', 'ai', 'nlp', '自然语言处理',
            '计算机视觉', 'computer vision', 'cv', '数据挖掘', 'data mining',
            '数据分析', 'data analysis', '大数据', 'big data', 'hadoop', 'spark', 'kafka',
            'flink', 'storm', 'hive', 'hbase', 'zookeeper',
            '前端开发', 'frontend', '后端开发', 'backend', '全栈开发', 'full stack',
            'web开发', '移动开发', 'mobile', 'ios', 'android', 'flutter', 'react native',
            'html', 'html5', 'css', 'css3', 'sass', 'scss', 'less', 'stylus',
            'bootstrap', 'tailwind', 'tailwindcss', 'material ui', 'ant design', 'element ui',
            'jquery', 'zepto', 'backbone', 'ember', 'svelte',
            'redux', 'mobx', 'vuex', 'pinia', 'context api',
            'webpack', 'vite', 'rollup', 'parcel', 'gulp', 'grunt',
            'npm', 'yarn', 'pnpm', 'bower', 'package manager',
            '测试', 'testing', '自动化测试', '自动化', 'automation',
            '单元测试', 'unit test', '集成测试', 'integration test',
            '端到端测试', 'e2e', 'selenium', 'webdriver', 'cypress', 'playwright',
            'jest', 'mocha', 'chai', 'jasmine', 'karma', 'pytest', 'unittest',
            'junit', 'testng', 'postman', 'jmeter', 'loadrunner',
            '安全', 'security', '网络安全', '信息安全', '渗透测试', 'penetration testing',
            'vulnerability', '漏洞', 'owasp', '防火墙', 'firewall', 'ids', 'ips',
            '项目管理', 'product management', '产品经理', 'pm', '产品设计',
            'ui设计', 'ux设计', 'user experience', '用户体验', '交互设计',
            'figma', 'sketch', 'axure', 'adobe xd', 'photoshop', 'ps', 'illustrator', 'ai',
            '中文', 'chinese', 'mandarin', '英语', 'english', '日语', 'japanese',
            '韩语', 'korean', '法语', 'french', '德语', 'german', '西班牙语', 'spanish'
        ]
        
        self.skill_synonyms = {
            'js': ['javascript'],
            'ts': ['typescript'],
            'reactjs': ['react', 'react.js'],
            'vuejs': ['vue', 'vue.js'],
            'nodejs': ['node.js'],
            'nextjs': ['next.js'],
            'es': ['elasticsearch'],
            'k8s': ['kubernetes'],
            'ml': ['机器学习', 'machine learning'],
            'ai': ['人工智能', 'artificial intelligence'],
            'cv': ['计算机视觉', 'computer vision'],
            'nlp': ['自然语言处理'],
            'pm': ['产品经理'],
            'ps': ['photoshop'],
            'aliyun': ['阿里云']
        }
        
        self.education_keywords = [
            '大学', '学院', '学校', 'university', 'college', 'school', 'institute', 'academy',
            '本科', '专科', '大专', '高职', '高中', '中专', '技校',
            '硕士', '研究生', '博士', '博士后', '学士', '学位', 'degree', 'diploma',
            '毕业', 'graduate', 'graduated', '在读', 'studying', 'enrolled',
            '计算机', '软件', '电子', '通信', '信息', '网络', '自动化', '电气',
            '机械', '土木', '建筑', '工程', 'engineering', '应用技术', '职业技术',
            'science', 'arts', 'business', '管理', '经济', '金融', '会计', '财务',
            '数学', '物理', '化学', '生物', '统计', '统计学', '应用数学',
            '中文系', '外语系', '法律系', '历史系', '哲学系', '社会学系',
            '211工程', '985工程', '双一流', '重点院校', '重点大学',
            '清北', '清华', '北大', '浙大', '复旦', '交大', '南大', '中科大'
        ]
        
        self.experience_keywords = [
            '工作经验', '工作经历', '职业经历', '职场经历', 'experience', 'employment',
            '工作', 'work', 'job', 'career', 'professional', '任职', '履职',
            '公司', '企业', '集团', '有限责任', '股份', '科技', '信息', '网络',
            '软件', '技术', '互联网', '电商', '金融科技', '科技公司',
            'service', 'inc', 'corp', 'corporation', 'ltd', 'co.', 'company', 'firm',
            '职位', '岗位', 'title', 'position', 'role', '职务', '职级',
            '项目', 'project', 'program', '项目经验', 'project experience',
            '负责', '主导', '牵头', '参与', '协助', '支持',
            'develop', 'developed', 'developing', 'design', 'designed', 'designing',
            'implement', 'implemented', 'implementing', 'build', 'built', 'building',
            'manage', 'managed', 'managing', 'lead', 'led', 'leading',
            'architecture', 'architect', '架构', '系统设计', 'technical design',
            '优化', 'optimize', 'optimized', 'refactor', '重构',
            '维护', 'maintain', 'maintained', '运维', 'operation',
            '年', '月', '日', '至今', '现在', '当前', 'present', 'current', 'now',
            'from', 'to', 'during', 'between', 'period', 'start', 'end',
            '2018', '2019', '2020', '2021', '2022', '2023', '2024', '2025',
            '2015', '2016', '2017', '2010', '2011', '2012', '2013', '2014'
        ]
        
        self.section_keywords = {
            'skills': ['技能', 'skills', '技术', '专业技能', '掌握技能', '专业能力',
                       '技术栈', 'tech stack', 'technologies', 'tools', '工具',
                       'IT技能', '编程技能', '软件技能', 'skill'],
            'education': ['教育', 'education', '学历', '教育背景', '学习经历',
                         '教育经历', 'academic background', 'school', 'university',
                         '求学经历', '毕业院校', '就读院校'],
            'experience': ['工作', 'experience', 'employment', '职业经历', '工作经历',
                          '工作经验', 'professional experience', 'work experience',
                          '职业经验', '职场经历', '从业经历', '任职经历',
                          'work history', 'employment history'],
            'projects': ['项目', 'project', '项目经验', 'project experience',
                        '项目经历', '参与项目', '主要项目', '项目作品',
                        'projects', 'project work'],
            'certifications': ['证书', 'certification', '资质', 'qualification',
                              '荣誉', '奖项', 'award', 'honor', '认证',
                              'certificates'],
            'languages': ['语言', 'language', '外语', '语言能力', '语种'],
            'contact': ['联系方式', '联系', 'contact', '电话', '邮箱', 'email', 'phone',
                       '联络方式', '联系方式', '个人信息', 'basic info', '个人资料']
        }
        
        self.header_keywords = [
            '姓名', 'name', '名字', '电话', 'phone', '手机', 'mobile', '邮箱', 'email',
            '地址', 'address', '所在地', 'location', '性别', 'gender', '年龄', 'age',
            '出生', 'birth', '出生日期', 'date of birth', '婚姻', 'marital', '政治面貌',
            'political status', '民族', 'ethnicity', '籍贯', 'hometown', '身高', 'height',
            '体重', 'weight', '照片', 'photo', '头像', 'avatar', '求职意向', 'position desired',
            '期望职位', 'desired position', '期望薪资', 'expected salary', '期望地点', 'expected location',
            '自我评价', 'self assessment', 'self evaluation', '个人简介', 'about me', 'profile',
            'summary', 'objective', '求职目标', 'career objective'
        ]
    
    def _init_patterns(self):
        self.patterns = {
            'email': [
                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
                r'\b[\w\.-]+@[\w\.-]+\.\w+\b',
                r'[a-zA-Z0-9_]+@[a-zA-Z0-9]+\.[a-zA-Z]{2,4}'
            ],
            'phone': [
                r'\b1[3-9]\d{9}\b',
                r'\+?86\s*1[3-9]\d{9}',
                r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
                r'\d{3}[-\s]?\d{4}[-\s]?\d{4}',
                r'\(\d{3}\)\s*\d{3}[-\s]?\d{4}',
                r'\+?\d{1,3}[-\s]?\(?\d{2,3}\)?[-\s]?\d{3,4}[-\s]?\d{4}',
                r'(?:电话|手机|mobile|phone|tel)[：:]\s*([\d+\-\s()]+)'
            ],
            'chinese_name': [
                r'^[\u4e00-\u9fa5]{2,4}$',
                r'^[\u4e00-\u9fa5]{2,4}·[\u4e00-\u9fa5]{1,2}$',
                r'^[\u4e00-\u9fa5]{2,3}（[\u4e00-\u9fa5]{1,2}）$',
                r'(?:姓名|name)[：:]\s*([\u4e00-\u9fa5]{2,4})'
            ],
            'english_name': [
                r'^[A-Z][a-z]+\s+[A-Z][a-z]+(\s+[A-Z][a-z]+)?$',
                r'^[A-Z][a-z]+-[A-Z][a-z]+\s+[A-Z][a-z]+$'
            ],
            'date_range': [
                r'(\d{4})\s*[-~至–_]\s*(\d{4}|至今|现在|目前|当前|present|current|now)',
                r'(\d{4})\s*年\s*(\d{1,2}|)\s*月\s*[-~至–]?\s*(\d{4}|至今|现在)\s*年\s*(\d{1,2}|)\s*月',
                r'(\d{4})/(\d{1,2})\s*[-~]\s*(\d{4}|至今)/(\d{1,2}|)',
                r'(\d{4}\.\d{1,2})\s*[-~至]\s*(\d{4}\.\d{1,2}|至今\.?|现在\.?)'
            ],
            'salary': [
                r'(\d{1,3})[Kk万]\s*[-~至]\s*(\d{1,3})[Kk万]',
                r'(\d{1,3})[Kk]\s*/?\s*(\d{1,2})?\s*薪?',
                r'(\d{1,4})[万]\s*/?\s*年'
            ],
            'degree': [
                r'(博士|博士后|Ph\.?D\.?|Doctor)',
                r'(硕士|研究生|Master|M\.?Sc\.?|M\.?A\.?)',
                r'(本科|学士|Bachelor|B\.?Sc\.?|B\.?A\.?|Undergraduate)',
                r'(专科|大专|高职|College|Associate|Diploma)',
                r'(高中|中专|技校|High School|Vocational)'
            ],
            'work_duration': [
                r'(\d+)\s*年?\s*(\d*)\s*个月?',
                r'(\d+)\s*year[s]?\s*(\d*)\s*month[s]?',
                r'(\d+)\s*\+?\s*年',
                r'(\d+)\s*\+?\s*year[s]?'
            ],
            'wechat': [
                r'(?:微信|wechat|WeChat|vx)[：:]\s*([a-zA-Z0-9_-]+)',
                r'微信[：:]?\s*([a-zA-Z][a-zA-Z0-9_-]{3,})'
            ],
            'qq': [
                r'(?:QQ|qq)[：:]\s*(\d{5,15})',
                r'QQ[：:]?\s*(\d{5,15})'
            ],
            'linkedin': [
                r'(?:LinkedIn|linkedin|领英)[：:]\s*(https?://[^\s]+)',
                r'linkedin\.com/in/[^\s]+'
            ],
            'github': [
                r'(?:GitHub|github)[：:]\s*(https?://[^\s]+)',
                r'github\.com/[^\s]+'
            ],
            'blog': [
                r'(?:博客|blog|Blog)[：:]\s*(https?://[^\s]+)',
                r'个人博客[：:]\s*(https?://[^\s]+)'
            ]
        }
    
    def _init_table_patterns(self):
        self.table_header_patterns = {
            'name': ['姓名', '名字', 'name', 'Name', 'NAME'],
            'phone': ['电话', '手机', 'mobile', 'phone', 'Phone', 'PHONE', '联系方式'],
            'email': ['邮箱', 'email', 'Email', 'EMAIL', 'e-mail', 'E-mail'],
            'education': ['学历', '教育', 'education', 'Education', '学校', 'university', 'college'],
            'skills': ['技能', '技术', 'skills', 'Skills', '专业技能', '技术栈'],
            'experience': ['工作', '公司', '企业', 'company', 'Company', '职位', 'position', 'Position'],
            'projects': ['项目', 'project', 'Project', '项目名称'],
            'date': ['时间', '日期', 'date', 'Date', '时间段', 'period', '起止时间']
        }
        
        self.table_section_markers = {
            'skills': ['技能', '技术能力', '专业技能', '掌握技能', 'IT技能'],
            'experience': ['工作经历', '工作经验', '职业经历', '任职经历'],
            'education': ['教育背景', '学习经历', '教育经历', '毕业院校'],
            'projects': ['项目经验', '项目经历', '参与项目']
        }
    
    def _extract_text_from_file(self, file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()
        
        extracted_data = {
            'text': '',
            'tables': [],
            'images': [],
            'metadata': {}
        }
        
        try:
            if ext == '.pdf':
                extracted_data = self._extract_text_from_pdf_advanced(file_path)
            elif ext in ['.docx', '.doc']:
                extracted_data = self._extract_text_from_docx_advanced(file_path)
            elif ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']:
                extracted_data = self._extract_text_from_image(file_path)
            elif ext == '.txt':
                extracted_data['text'] = self._extract_text_from_txt(file_path)
            else:
                logger.warning(f"不支持的文件格式: {ext}，尝试按文本处理")
                extracted_data['text'] = self._extract_text_from_txt(file_path)
            
            self._last_extracted_data = extracted_data
            return extracted_data['text']
            
        except Exception as e:
            logger.error(f"文件文本提取失败: {e}")
            raise
    
    def _extract_text_from_pdf_advanced(self, file_path: str) -> Dict[str, Any]:
        result = {
            'text': '',
            'tables': [],
            'images': [],
            'metadata': {}
        }
        
        all_text_parts = []
        tables = []
        
        if HAS_PDFPLUMBER:
            try:
                with pdfplumber.open(file_path) as pdf:
                    result['metadata'] = pdf.metadata
                    
                    for page_num, page in enumerate(pdf.pages):
                        page_text = page.extract_text() or ""
                        all_text_parts.append(page_text)
                        
                        page_tables = page.extract_tables()
                        for table in page_tables:
                            if table and len(table) > 0:
                                parsed_table = self._process_table(table, page_num)
                                tables.append(parsed_table)
                                
                                table_text = self._table_to_text(table)
                                if table_text.strip():
                                    all_text_parts.append("\n" + table_text)
                        
                        if HAS_FITZ:
                            try:
                                page_images = self._extract_images_from_pdf_page(file_path, page_num)
                                result['images'].extend(page_images)
                            except Exception as e:
                                logger.debug(f"PDF图片提取失败: {e}")
                
                if all_text_parts:
                    result['text'] = self._normalize_text('\n'.join(all_text_parts))
                    result['tables'] = tables
                    logger.info(f"使用 pdfplumber 高级提取成功，处理了 {len(tables)} 个表格")
                    self.parse_stats['tables_processed'] += len(tables)
                    return result
                    
            except Exception as e:
                logger.warning(f"pdfplumber 高级提取失败: {e}，尝试备用方法")
        
        if HAS_PYPDF2:
            try:
                with open(file_path, 'rb') as file:
                    reader = PyPDF2.PdfReader(file)
                    result['metadata'] = reader.metadata
                    
                    for page in reader.pages:
                        page_text = page.extract_text() or ""
                        all_text_parts.append(page_text)
                    
                    result['text'] = self._normalize_text('\n'.join(all_text_parts))
                    logger.info("使用 PyPDF2 提取 PDF 文本")
                    return result
            except Exception as e:
                logger.error(f"PyPDF2 提取失败: {e}")
        
        if HAS_FITZ:
            try:
                doc = fitz.open(file_path)
                result['metadata'] = doc.metadata
                
                for page in doc:
                    page_text = page.get_text()
                    all_text_parts.append(page_text)
                
                result['text'] = self._normalize_text('\n'.join(all_text_parts))
                logger.info("使用 fitz (PyMuPDF) 提取 PDF 文本")
                return result
            except Exception as e:
                logger.error(f"fitz 提取失败: {e}")
        
        raise ImportError("没有可用的 PDF 解析库，请安装 pdfplumber 或 PyPDF2 或 fitz")
    
    def _process_table(self, table: List[List[str]], page_num: int) -> ParsedTable:
        if not table or len(table) == 0:
            return ParsedTable(TableType.CONTENT, table, {})
        
        extracted_data = {}
        
        header_row = table[0] if table else []
        header_lower = [str(h).lower().strip() if h else '' for h in header_row]
        
        table_type = TableType.CONTENT
        
        for marker_type, markers in self.table_section_markers.items():
            for marker in markers:
                marker_lower = marker.lower()
                if any(marker_lower in str(cell).lower() for row in table for cell in row if cell):
                    if marker_type == 'skills':
                        table_type = TableType.SKILLS
                    elif marker_type == 'experience':
                        table_type = TableType.EXPERIENCE
                    elif marker_type == 'education':
                        table_type = TableType.EDUCATION
                    elif marker_type == 'projects':
                        table_type = TableType.PROJECTS
                    break
        
        if table_type == TableType.CONTENT:
            for col_idx, header in enumerate(header_lower):
                for field, patterns in self.table_header_patterns.items():
                    for pattern in patterns:
                        if pattern.lower() in header:
                            for row in table[1:]:
                                if col_idx < len(row) and row[col_idx]:
                                    if field not in extracted_data:
                                        extracted_data[field] = []
                                    extracted_data[field].append(str(row[col_idx]).strip())
                            break
        
        if len(table) == 2 and len(table[0]) <= 3:
            for col_idx in range(len(table[0])):
                header = str(table[0][col_idx]).lower().strip() if table[0][col_idx] else ''
                value = str(table[1][col_idx]).strip() if col_idx < len(table[1]) and table[1][col_idx] else ''
                
                if value:
                    for field, patterns in self.table_header_patterns.items():
                        for pattern in patterns:
                            if pattern.lower() in header:
                                if field not in extracted_data:
                                    extracted_data[field] = []
                                extracted_data[field].append(value)
                                break
        
        return ParsedTable(table_type, table, extracted_data)
    
    def _table_to_text(self, table: List[List[str]]) -> str:
        lines = []
        for row in table:
            row_text = " | ".join([str(cell).strip() if cell else "" for cell in row if cell])
            if row_text.strip():
                lines.append(row_text)
        return "\n".join(lines)
    
    def _extract_images_from_pdf_page(self, pdf_path: str, page_num: int) -> List[ParsedImage]:
        if not HAS_FITZ or not HAS_PIL:
            return []
        
        images = []
        
        try:
            doc = fitz.open(pdf_path)
            page = doc[page_num]
            
            image_list = page.get_images(full=True)
            
            for img_index, img in enumerate(image_list):
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                
                parsed_image = self._process_image_bytes(image_bytes)
                if parsed_image:
                    images.append(parsed_image)
            
            doc.close()
        except Exception as e:
            logger.debug(f"PDF图片提取失败: {e}")
        
        return images
    
    def _extract_text_from_docx_advanced(self, file_path: str) -> Dict[str, Any]:
        if not HAS_DOCX:
            raise ImportError("请安装 python-docx 库来解析 Word 文档")
        
        result = {
            'text': '',
            'tables': [],
            'images': [],
            'metadata': {}
        }
        
        all_text_parts = []
        tables = []
        
        try:
            doc = Document(file_path)
            
            for section in doc.sections:
                header = section.header
                for para in header.paragraphs:
                    if para.text.strip():
                        all_text_parts.insert(0, para.text)
                
                footer = section.footer
                for para in footer.paragraphs:
                    if para.text.strip():
                        all_text_parts.append(para.text)
            
            for para in doc.paragraphs:
                if para.text.strip():
                    all_text_parts.append(para.text)
            
            for table_idx, table in enumerate(doc.tables):
                table_data = []
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text)
                    table_data.append(row_data)
                
                if table_data and len(table_data) > 0:
                    parsed_table = self._process_table(table_data, 0)
                    tables.append(parsed_table)
                    
                    table_text = self._table_to_text(table_data)
                    if table_text.strip():
                        all_text_parts.append("\n" + table_text)
            
            result['tables'] = tables
            self.parse_stats['tables_processed'] += len(tables)
            
            for rel in doc.part.rels.values():
                if "image" in rel.target_ref:
                    try:
                        image_bytes = rel.target_part.blob
                        parsed_image = self._process_image_bytes(image_bytes)
                        if parsed_image:
                            result['images'].append(parsed_image)
                    except Exception as e:
                        logger.debug(f"Word文档图片提取失败: {e}")
            
            result['text'] = self._normalize_text('\n'.join(all_text_parts))
            logger.info(f"成功提取 Word 文档文本，处理了 {len(tables)} 个表格")
            return result
            
        except Exception as e:
            logger.error(f"Word 文档解析失败: {e}")
            raise
    
    def _extract_text_from_image(self, file_path: str) -> Dict[str, Any]:
        result = {
            'text': '',
            'tables': [],
            'images': [],
            'metadata': {}
        }
        
        if not HAS_PIL:
            logger.error("需要安装 PIL 库来处理图片")
            return result
        
        try:
            image = Image.open(file_path)
            parsed_image = self._process_image(image)
            
            if parsed_image:
                result['text'] = parsed_image.text
                result['images'].append(parsed_image)
                
                if parsed_image.ocr_used:
                    self.parse_stats['ocr_used'] += 1
                if parsed_image.has_qr:
                    self.parse_stats['qr_found'] += 1
            
            logger.info(f"图片处理完成，OCR文本长度: {len(result['text'])}")
            return result
            
        except Exception as e:
            logger.error(f"图片处理失败: {e}")
            return result
    
    def _process_image_bytes(self, image_bytes: bytes) -> Optional[ParsedImage]:
        if not HAS_PIL:
            return None
        
        try:
            image = Image.open(io.BytesIO(image_bytes))
            return self._process_image(image)
        except Exception as e:
            logger.debug(f"图片字节处理失败: {e}")
            return None
    
    def _process_image(self, image: Image.Image) -> Optional[ParsedImage]:
        text = ""
        has_qr = False
        qr_data = None
        ocr_used = False
        
        if HAS_QR:
            try:
                import numpy as np
                image_np = np.array(image)
                qr_codes = pyzbar.decode(image_np)
                
                for qr in qr_codes:
                    qr_text = qr.data.decode('utf-8')
                    qr_data = qr_text
                    has_qr = True
                    text += "\n" + qr_text
                    logger.info(f"识别到二维码: {qr_text[:50]}...")
            except Exception as e:
                logger.debug(f"二维码识别失败: {e}")
        
        if HAS_TESSERACT:
            try:
                try:
                    text += "\n" + pytesseract.image_to_string(image, lang='chi_sim+eng')
                except Exception:
                    try:
                        text += "\n" + pytesseract.image_to_string(image, lang='eng')
                    except Exception:
                        text += "\n" + pytesseract.image_to_string(image)
                
                ocr_used = True
                logger.info(f"OCR 文本提取完成，长度: {len(text)}")
            except Exception as e:
                logger.debug(f"OCR 处理失败: {e}")
        
        return ParsedImage(
            text=text,
            has_qr=has_qr,
            qr_data=qr_data,
            ocr_used=ocr_used
        )
    
    def _extract_text_from_txt(self, file_path: str) -> str:
        encodings = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'utf-16', 'latin-1']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding, errors='strict') as file:
                    text = file.read()
                logger.info(f"使用编码 {encoding} 成功读取文本文件")
                return self._normalize_text(text)
            except (UnicodeDecodeError, UnicodeError):
                continue
        
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            text = file.read()
        logger.warning("使用容错模式读取文本文件，可能存在编码问题")
        return self._normalize_text(text)
    
    def _normalize_text(self, text: str) -> str:
        text = re.sub(r'\r\n', '\n', text)
        text = re.sub(r'\r', '\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'•|●|○|■|□|※|★|☆|◆|◇|►|▪|▫|■|□|●|○', '-', text)
        text = re.sub(r'[　]+', ' ', text)
        text = re.sub(r'[│├└┌┐┘┴┬┤]', ' | ', text)
        text = text.strip()
        
        return text
    
    def _extract_key_fields_from_tables(self) -> Dict[str, Any]:
        if not hasattr(self, '_last_extracted_data'):
            return {}
        
        extracted = {}
        tables_data = self._last_extracted_data.get('tables', [])
        
        for parsed_table in tables_data:
            table_data = parsed_table.extracted_data
            
            if 'name' in table_data:
                names = [n for n in table_data['name'] if n and len(n) >= 2]
                if names and not extracted.get('name'):
                    extracted['name'] = names[0]
            
            if 'phone' in table_data:
                phones = []
                for p in table_data['phone']:
                    phone_match = self._extract_phone(str(p))
                    if phone_match:
                        phones.append(phone_match)
                if phones and not extracted.get('phone'):
                    extracted['phone'] = phones[0]
            
            if 'email' in table_data:
                emails = []
                for e in table_data['email']:
                    email_match = self._extract_email(str(e))
                    if email_match:
                        emails.append(email_match)
                if emails and not extracted.get('email'):
                    extracted['email'] = emails[0]
        
        return extracted
    
    def _extract_name(self, text: str, lines: List[str]) -> Optional[str]:
        logger.debug("开始提取姓名...")
        
        if hasattr(self, '_last_extracted_data'):
            table_fields = self._extract_key_fields_from_tables()
            if table_fields.get('name'):
                logger.info(f"从表格中提取到姓名: {table_fields['name']}")
                return table_fields['name']
        
        if hasattr(self, '_last_extracted_data'):
            images = self._last_extracted_data.get('images', [])
            for img in images:
                if img.has_qr and img.qr_data:
                    name_from_qr = self._extract_name_from_qr(img.qr_data)
                    if name_from_qr:
                        logger.info(f"从二维码中提取到姓名: {name_from_qr}")
                        return name_from_qr
        
        for i, line in enumerate(lines[:15]):
            line = line.strip()
            if not line or len(line) < 2 or len(line) > 30:
                continue
            
            label_match = re.search(r'(?:姓名|name|名字)[：:]\s*([\u4e00-\u9fa5]{2,4})', line, re.IGNORECASE)
            if label_match:
                name = label_match.group(1).strip()
                if 2 <= len(name) <= 10:
                    logger.info(f"从标签格式提取到姓名: {name}")
                    return name
            
            for pattern in self.patterns['chinese_name']:
                if re.match(pattern, line):
                    if not re.search(r'(公司|大学|学院|学校|科技|软件|信息|网络|技术|集团|企业|有限公司|股份)', line):
                        logger.info(f"从第 {i+1} 行提取到中文名: {line}")
                        return line
            
            for pattern in self.patterns['english_name']:
                if re.match(pattern, line):
                    if not re.search(r'(Inc|Corp|Ltd|Company|University|College)', line, re.IGNORECASE):
                        logger.info(f"从第 {i+1} 行提取到英文名: {line}")
                        return line
        
        if self.nlp:
            try:
                doc = self.nlp(text[:2000])
                for ent in doc.ents:
                    if ent.label_ == 'PERSON':
                        name = ent.text.strip()
                        if 2 <= len(name) <= 20:
                            logger.info(f"通过 NLP 提取到姓名: {name}")
                            return name
            except Exception as e:
                logger.warning(f"NLP 姓名提取失败: {e}")
        
        email = self._extract_email(text)
        if email:
            username = email.split('@')[0]
            username = re.sub(r'[._-]', ' ', username)
            username = username.title()
            if len(username) <= 20:
                logger.info(f"从邮箱推断姓名: {username}")
                return username
        
        logger.warning("未能提取到姓名")
        return None
    
    def _extract_name_from_qr(self, qr_data: str) -> Optional[str]:
        patterns = [
            r'姓名[：:]\s*([\u4e00-\u9fa5]{2,4})',
            r'FN[：:]\s*([\u4e00-\u9fa5A-Za-z\s]+)',
            r'N[：:]\s*([\u4e00-\u9fa5A-Za-z\s]+)',
            r'姓名[:：]\s*([^\n\r,，;；]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, qr_data)
            if match:
                name = match.group(1).strip()
                if 2 <= len(name) <= 20:
                    return name
        
        chinese_names = re.findall(r'[\u4e00-\u9fa5]{2,4}', qr_data)
        if chinese_names:
            for name in chinese_names:
                if not re.search(r'(公司|大学|学院|学校|科技|软件)', name):
                    return name
        
        return None
    
    def _extract_email(self, text: str) -> Optional[str]:
        logger.debug("开始提取邮箱...")
        
        if hasattr(self, '_last_extracted_data'):
            table_fields = self._extract_key_fields_from_tables()
            if table_fields.get('email'):
                logger.info(f"从表格中提取到邮箱: {table_fields['email']}")
                return table_fields['email']
        
        for pattern in self.patterns['email']:
            matches = re.findall(pattern, text)
            for match in matches:
                email = match.strip()
                if re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
                    logger.info(f"提取到邮箱: {email}")
                    return email
        
        logger.warning("未能提取到邮箱")
        return None
    
    def _extract_phone(self, text: str) -> Optional[str]:
        logger.debug("开始提取电话...")
        
        if hasattr(self, '_last_extracted_data'):
            table_fields = self._extract_key_fields_from_tables()
            if table_fields.get('phone'):
                logger.info(f"从表格中提取到电话: {table_fields['phone']}")
                return table_fields['phone']
        
        clean_text = re.sub(r'[-_\s()（）]+', '', text)
        
        for pattern in self.patterns['phone']:
            matches = re.findall(pattern, clean_text)
            for match in matches:
                if isinstance(match, tuple):
                    phone = ''.join(match)
                else:
                    phone = match
                
                phone = re.sub(r'[^\d+]', '', phone)
                
                if len(phone) >= 10:
                    logger.info(f"提取到电话: {phone}")
                    return phone
        
        label_patterns = [
            r'(?:电话|手机|mobile|phone|tel)[：:]\s*([\d+\-\s()（）]+)',
            r'(?:联系|联络)[：:].*?(\d{11})',
        ]
        
        for pattern in label_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                phone = re.sub(r'[^\d+]', '', str(match))
                if len(phone) >= 10:
                    logger.info(f"从标签格式提取到电话: {phone}")
                    return phone
        
        logger.warning("未能提取到电话")
        return None
    
    def _extract_skills(self, text: str, sections: Dict[str, List[str]]) -> List[str]:
        logger.debug("开始提取技能...")
        
        skills = set()
        text_lower = text.lower()
        
        if hasattr(self, '_last_extracted_data'):
            tables_data = self._last_extracted_data.get('tables', [])
            for parsed_table in tables_data:
                if parsed_table.table_type == TableType.SKILLS:
                    for row in parsed_table.rows:
                        for cell in row:
                            if cell:
                                cell_skills = self._extract_skills_from_text(str(cell))
                                skills.update(cell_skills)
        
        for section_type, section_contents in sections.items():
            if section_type in ['skills', 'projects', 'experience']:
                for content in section_contents:
                    content_lower = content.lower()
                    for skill in self.skill_keywords:
                        skill_lower = skill.lower()
                        if skill_lower in content_lower:
                            normalized_skill = self._normalize_skill(skill)
                            skills.add(normalized_skill)
        
        if not skills:
            for skill in self.skill_keywords:
                skill_lower = skill.lower()
                if skill_lower in text_lower:
                    if not re.search(rf'\b{re.escape(skill_lower)}\b', text_lower):
                        if len(skill_lower) > 3:
                            context_pattern = rf'[\s，。；：、,.;:]({re.escape(skill_lower)})[\s，。；：、,.;:]'
                            if not re.search(context_pattern, text_lower):
                                continue
                    
                    normalized_skill = self._normalize_skill(skill)
                    skills.add(normalized_skill)
        
        skills = self._expand_skill_synonyms(skills)
        
        skill_list = sorted(list(skills), key=len, reverse=True)
        logger.info(f"提取到 {len(skill_list)} 个技能")
        return skill_list
    
    def _extract_skills_from_text(self, text: str) -> set:
        skills = set()
        text_lower = text.lower()
        
        for skill in self.skill_keywords:
            skill_lower = skill.lower()
            if skill_lower in text_lower:
                normalized_skill = self._normalize_skill(skill)
                skills.add(normalized_skill)
        
        return skills
    
    def _normalize_skill(self, skill: str) -> str:
        skill = skill.strip().lower()
        
        skill_map = {
            'js': 'JavaScript',
            'javascript': 'JavaScript',
            'ts': 'TypeScript',
            'typescript': 'TypeScript',
            'react': 'React',
            'react.js': 'React',
            'reactjs': 'React',
            'vue': 'Vue.js',
            'vue.js': 'Vue.js',
            'vuejs': 'Vue.js',
            'node.js': 'Node.js',
            'nodejs': 'Node.js',
            'next.js': 'Next.js',
            'nextjs': 'Next.js',
            'docker': 'Docker',
            'kubernetes': 'Kubernetes',
            'k8s': 'Kubernetes',
            'es': 'Elasticsearch',
            'elasticsearch': 'Elasticsearch',
            'redis': 'Redis',
            'mongodb': 'MongoDB',
            'mysql': 'MySQL',
            'postgresql': 'PostgreSQL',
            'postgres': 'PostgreSQL',
            'python': 'Python',
            'java': 'Java',
            'c++': 'C++',
            'c#': 'C#',
            'go': 'Go',
            'golang': 'Go',
            'rust': 'Rust',
            'php': 'PHP',
            'ruby': 'Ruby',
            'swift': 'Swift',
            'kotlin': 'Kotlin',
            'scala': 'Scala',
            'r': 'R',
            'sql': 'SQL',
            'aws': 'AWS',
            'azure': 'Azure',
            'gcp': 'GCP',
            'linux': 'Linux',
            'git': 'Git',
            'devops': 'DevOps',
            'ci/cd': 'CI/CD',
            'agile': '敏捷开发',
            'scrum': 'Scrum',
            'ai': 'AI',
            'ml': '机器学习',
            'nlp': 'NLP',
            'cv': '计算机视觉',
            'ui': 'UI设计',
            'ux': 'UX设计',
            'ps': 'Photoshop',
            'pm': '产品经理'
        }
        
        if skill in skill_map:
            return skill_map[skill]
        
        words = skill.replace('-', ' ').replace('_', ' ').split()
        return ' '.join(word.capitalize() if word.lower() not in ['and', 'or', 'of', 'in', 'on'] else word for word in words)
    
    def _expand_skill_synonyms(self, skills: set) -> set:
        expanded = set(skills)
        
        for skill in skills:
            skill_lower = skill.lower()
            for canonical, synonyms in self.skill_synonyms.items():
                if skill_lower == canonical or skill_lower in [s.lower() for s in synonyms]:
                    expanded.add(self._normalize_skill(canonical))
                    for syn in synonyms:
                        expanded.add(self._normalize_skill(syn))
        
        return expanded
    
    def _extract_education(self, text: str, sections: Dict[str, List[str]], lines: List[str]) -> List[Dict[str, Any]]:
        logger.debug("开始提取教育背景...")
        
        education_list = []
        
        if hasattr(self, '_last_extracted_data'):
            tables_data = self._last_extracted_data.get('tables', [])
            for parsed_table in tables_data:
                if parsed_table.table_type == TableType.EDUCATION:
                    table_entries = self._parse_education_table(parsed_table.rows)
                    education_list.extend(table_entries)
        
        if 'education' in sections:
            for content in sections['education']:
                edu_entries = self._parse_education_section(content)
                education_list.extend(edu_entries)
        
        if not education_list:
            education_list = self._extract_education_from_text(text, lines)
        
        education_list = [e for e in education_list if e]
        
        logger.info(f"提取到 {len(education_list)} 条教育背景")
        return education_list
    
    def _parse_education_table(self, table: List[List[str]]) -> List[Dict[str, Any]]:
        entries = []
        
        if not table or len(table) < 2:
            return entries
        
        headers = [str(h).lower().strip() if h else '' for h in table[0]]
        
        school_col = None
        degree_col = None
        date_col = None
        major_col = None
        
        for col_idx, header in enumerate(headers):
            if '学校' in header or '大学' in header or '学院' in header or 'university' in header or 'college' in header:
                school_col = col_idx
            elif '学历' in header or '学位' in header or 'degree' in header:
                degree_col = col_idx
            elif '时间' in header or '日期' in header or 'date' in header or 'period' in header:
                date_col = col_idx
            elif '专业' in header or 'major' in header or 'department' in header:
                major_col = col_idx
        
        for row in table[1:]:
            if not row:
                continue
            
            entry = {}
            
            if school_col is not None and school_col < len(row) and row[school_col]:
                entry['school'] = str(row[school_col]).strip()
            
            if degree_col is not None and degree_col < len(row) and row[degree_col]:
                entry['degree'] = self._normalize_degree(str(row[degree_col]).strip())
            
            if date_col is not None and date_col < len(row) and row[date_col]:
                entry['period'] = str(row[date_col]).strip()
            
            if major_col is not None and major_col < len(row) and row[major_col]:
                entry['major'] = str(row[major_col]).strip()
            
            if entry:
                entries.append(self._clean_education_entry(entry))
        
        return entries
    
    def _parse_education_section(self, content: str) -> List[Dict[str, Any]]:
        entries = []
        lines = content.split('\n')
        
        current_entry = {}
        
        for line in lines:
            line = line.strip()
            if not line:
                if current_entry:
                    entries.append(self._clean_education_entry(current_entry))
                    current_entry = {}
                continue
            
            for pattern in self.patterns['date_range']:
                matches = re.search(pattern, line)
                if matches:
                    groups = matches.groups()
                    if len(groups) >= 2:
                        start = groups[0]
                        end = groups[1] if len(groups) > 1 else ''
                        current_entry['period'] = f"{start} - {end}"
                        line = re.sub(pattern, '', line).strip()
                    break
            
            for pattern in self.patterns['degree']:
                matches = re.search(pattern, line, re.IGNORECASE)
                if matches:
                    degree = matches.group(1)
                    current_entry['degree'] = self._normalize_degree(degree)
                    break
            
            school_keywords = ['大学', '学院', '学校', 'university', 'college', 'institute', 'academy']
            for keyword in school_keywords:
                if keyword.lower() in line.lower():
                    if 'school' not in current_entry:
                        current_entry['school'] = line
                    elif line.lower() not in current_entry['school'].lower():
                        current_entry['school'] += ' ' + line
                    break
            
            major_keywords = ['专业', '系', '学院', 'department', 'major', 'field', 'program']
            for keyword in major_keywords:
                if keyword.lower() in line.lower():
                    if 'major' not in current_entry:
                        current_entry['major'] = line
                    break
            
            if not any(key in current_entry for key in ['school', 'degree', 'major', 'period']):
                if 'description' not in current_entry:
                    current_entry['description'] = line
                else:
                    current_entry['description'] += ' ' + line
        
        if current_entry:
            entries.append(self._clean_education_entry(current_entry))
        
        return entries
    
    def _clean_education_entry(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        cleaned = {}
        
        for key, value in entry.items():
            if isinstance(value, str):
                value = re.sub(r'[\s\u3000]+', ' ', value).strip()
                value = re.sub(r'^[-•●\s]+', '', value)
                if value:
                    cleaned[key] = value
            else:
                cleaned[key] = value
        
        return cleaned
    
    def _normalize_degree(self, degree: str) -> str:
        degree_lower = degree.lower()
        
        degree_map = {
            '博士': '博士',
            'ph.d': '博士',
            'phd': '博士',
            'doctor': '博士',
            '博士后': '博士后',
            '硕士': '硕士',
            'master': '硕士',
            'm.sc': '硕士',
            'm.eng': '硕士',
            '研究生': '硕士',
            '本科': '本科',
            '学士': '本科',
            'bachelor': '本科',
            'b.sc': '本科',
            'b.eng': '本科',
            'undergraduate': '本科',
            '专科': '专科',
            '大专': '专科',
            'college': '专科',
            'associate': '专科',
            'diploma': '专科',
            '高职': '专科',
            '高中': '高中',
            'high school': '高中',
            '中专': '中专',
            '技校': '技校'
        }
        
        for key, value in degree_map.items():
            if key in degree_lower:
                return value
        
        return degree
    
    def _extract_education_from_text(self, text: str, lines: List[str]) -> List[Dict[str, Any]]:
        entries = []
        
        for i, line in enumerate(lines):
            line_lower = line.lower()
            
            for keyword in ['大学', '学院', 'university', 'college', 'institute']:
                if keyword in line_lower:
                    entry = {'school': line.strip()}
                    
                    for pattern in self.patterns['date_range']:
                        matches = re.search(pattern, line)
                        if matches:
                            groups = matches.groups()
                            entry['period'] = f"{groups[0]} - {groups[1] if len(groups) > 1 else ''}"
                            break
                    
                    for pattern in self.patterns['degree']:
                        matches = re.search(pattern, line, re.IGNORECASE)
                        if matches:
                            entry['degree'] = self._normalize_degree(matches.group(1))
                            break
                    
                    for offset in [-2, -1, 1, 2]:
                        if 0 <= i + offset < len(lines):
                            adjacent_line = lines[i + offset].lower()
                            for pattern in self.patterns['degree']:
                                if not entry.get('degree'):
                                    matches = re.search(pattern, adjacent_line, re.IGNORECASE)
                                    if matches:
                                        entry['degree'] = self._normalize_degree(matches.group(1))
                                        break
                            
                            if 'major' not in entry:
                                major_keywords = ['专业', '系', 'department', 'major']
                                for mk in major_keywords:
                                    if mk in adjacent_line:
                                        entry['major'] = lines[i + offset].strip()
                                        break
                    
                    if not any(e.get('school') == entry['school'] for e in entries):
                        entries.append(entry)
                    break
        
        return entries
    
    def _extract_experience(self, text: str, sections: Dict[str, List[str]], lines: List[str]) -> List[Dict[str, Any]]:
        logger.debug("开始提取工作经验...")
        
        experience_list = []
        
        if hasattr(self, '_last_extracted_data'):
            tables_data = self._last_extracted_data.get('tables', [])
            for parsed_table in tables_data:
                if parsed_table.table_type == TableType.EXPERIENCE:
                    table_entries = self._parse_experience_table(parsed_table.rows)
                    experience_list.extend(table_entries)
        
        for section_type in ['experience', 'projects']:
            if section_type in sections:
                for content in sections[section_type]:
                    entries = self._parse_experience_section(content, section_type)
                    experience_list.extend(entries)
        
        if not experience_list:
            experience_list = self._extract_experience_from_text(text, lines)
        
        experience_list = [e for e in experience_list if e]
        
        logger.info(f"提取到 {len(experience_list)} 条工作/项目经验")
        return experience_list
    
    def _parse_experience_table(self, table: List[List[str]]) -> List[Dict[str, Any]]:
        entries = []
        
        if not table or len(table) < 2:
            return entries
        
        headers = [str(h).lower().strip() if h else '' for h in table[0]]
        
        company_col = None
        position_col = None
        date_col = None
        desc_col = None
        
        for col_idx, header in enumerate(headers):
            if '公司' in header or '企业' in header or 'company' in header or 'employer' in header:
                company_col = col_idx
            elif '职位' in header or '岗位' in header or 'position' in header or 'title' in header or 'role' in header:
                position_col = col_idx
            elif '时间' in header or '日期' in header or 'date' in header or 'period' in header or '起止' in header:
                date_col = col_idx
            elif '描述' in header or 'description' in header or '职责' in header or '工作内容' in header:
                desc_col = col_idx
        
        for row in table[1:]:
            if not row:
                continue
            
            entry = {}
            
            if company_col is not None and company_col < len(row) and row[company_col]:
                entry['company'] = str(row[company_col]).strip()
            
            if position_col is not None and position_col < len(row) and row[position_col]:
                entry['position'] = str(row[position_col]).strip()
            
            if date_col is not None and date_col < len(row) and row[date_col]:
                entry['period'] = str(row[date_col]).strip()
                
                date_match = re.search(self.patterns['date_range'][0], entry['period'])
                if date_match:
                    groups = date_match.groups()
                    if len(groups) >= 2:
                        years = self._calculate_experience_years(groups[0], groups[1])
                        if years:
                            entry['duration_years'] = years
            
            if desc_col is not None and desc_col < len(row) and row[desc_col]:
                entry['description'] = str(row[desc_col]).strip()
            
            if entry:
                entries.append(self._clean_experience_entry(entry))
        
        return entries
    
    def _parse_experience_section(self, content: str, section_type: str) -> List[Dict[str, Any]]:
        entries = []
        lines = content.split('\n')
        
        current_entry = {}
        is_project = section_type == 'projects'
        
        for line in lines:
            line = line.strip()
            if not line:
                if current_entry:
                    entries.append(self._clean_experience_entry(current_entry))
                    current_entry = {}
                continue
            
            for pattern in self.patterns['date_range']:
                matches = re.search(pattern, line)
                if matches:
                    groups = matches.groups()
                    if len(groups) >= 2:
                        start = groups[0]
                        end = groups[1] if len(groups) > 1 else ''
                        current_entry['period'] = f"{start} - {end}"
                        
                        years = self._calculate_experience_years(start, end)
                        if years:
                            current_entry['duration_years'] = years
                        
                        line = re.sub(pattern, '', line).strip()
                    break
            
            company_keywords = [
                '公司', '企业', '集团', '有限责任', '股份', '科技', '信息', '网络',
                '软件', '技术', '互联网', '电商', 'service', 'inc', 'corp', 'corporation',
                'ltd', 'co.', 'company', 'firm', '银行', '证券', '保险', '基金', '投资'
            ]
            
            found_company = False
            for keyword in company_keywords:
                if keyword.lower() in line.lower():
                    if 'company' not in current_entry or len(line) > len(current_entry.get('company', '')):
                        current_entry['company'] = line
                    found_company = True
                    break
            
            if is_project and 'project' not in current_entry and not found_company:
                for keyword in ['项目', 'project', '系统', '平台', '产品']:
                    if keyword in line:
                        current_entry['project'] = line
                        current_entry['is_project'] = True
                        break
            
            title_keywords = [
                '工程师', '经理', '主管', '总监', '专员', '分析师', '设计师', '开发',
                '测试', '运维', '产品', '架构师', '技术', '负责人', 'leader',
                'engineer', 'manager', 'developer', 'designer', 'analyst', 'lead',
                'senior', 'junior', 'intern', '实习生', '高级', '资深', '首席'
            ]
            
            for keyword in title_keywords:
                if keyword.lower() in line.lower():
                    if 'position' not in current_entry or len(line) > len(current_entry.get('position', '')):
                        if not any(ck in line.lower() for ck in [k.lower() for k in company_keywords]):
                            current_entry['position'] = line
                    break
            
            if any(key in current_entry for key in ['company', 'position', 'period', 'project']):
                if 'description' not in current_entry:
                    current_entry['description'] = line
                elif line not in current_entry['description']:
                    current_entry['description'] += ' ' + line
            else:
                if 'description' not in current_entry:
                    current_entry['description'] = line
                else:
                    current_entry['description'] += ' ' + line
        
        if current_entry:
            entries.append(self._clean_experience_entry(current_entry))
        
        return entries
    
    def _clean_experience_entry(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        cleaned = {}
        
        for key, value in entry.items():
            if isinstance(value, str):
                value = re.sub(r'[\s\u3000]+', ' ', value).strip()
                value = re.sub(r'^[-•●\d\s.]+', '', value)
                if value:
                    cleaned[key] = value
            else:
                cleaned[key] = value
        
        if cleaned.get('description') and len(cleaned['description']) < 10:
            if not any(k in cleaned for k in ['company', 'position', 'period', 'project']):
                return {}
        
        return cleaned
    
    def _calculate_experience_years(self, start: str, end: str) -> Optional[float]:
        try:
            start_year = int(re.search(r'(\d{4})', start).group(1))
            
            if end.lower() in ['至今', '现在', '目前', '当前', 'present', 'current', 'now']:
                end_year = datetime.now().year
            else:
                end_match = re.search(r'(\d{4})', end)
                if end_match:
                    end_year = int(end_match.group(1))
                else:
                    return None
            
            return round(end_year - start_year + (0 if start_year == end_year else 0.5), 1)
            
        except (AttributeError, ValueError):
            return None
    
    def _extract_experience_from_text(self, text: str, lines: List[str]) -> List[Dict[str, Any]]:
        entries = []
        
        for i, line in enumerate(lines):
            line_lower = line.lower()
            
            for pattern in self.patterns['date_range']:
                matches = re.search(pattern, line)
                if matches:
                    entry = {}
                    groups = matches.groups()
                    entry['period'] = f"{groups[0]} - {groups[1] if len(groups) > 1 else ''}"
                    
                    years = self._calculate_experience_years(groups[0], groups[1] if len(groups) > 1 else '')
                    if years:
                        entry['duration_years'] = years
                    
                    for offset in range(-5, 5):
                        if 0 <= i + offset < len(lines):
                            adj_line = lines[i + offset]
                            adj_lower = adj_line.lower()
                            
                            company_keywords = ['公司', '企业', '集团', '科技', '软件', '互联网', 'inc', 'corp', 'ltd', 'company']
                            for ck in company_keywords:
                                if ck.lower() in adj_lower and 'company' not in entry:
                                    entry['company'] = adj_line.strip()
                                    break
                            
                            title_keywords = ['工程师', '经理', '主管', '开发', '设计师', 'engineer', 'manager', 'developer']
                            for tk in title_keywords:
                                if tk.lower() in adj_lower and 'position' not in entry:
                                    entry['position'] = adj_line.strip()
                                    break
                    
                    if entry:
                        if not any(e.get('period') == entry['period'] for e in entries):
                            entries.append(entry)
                    break
        
        return entries
    
    def _extract_sections(self, text: str, lines: List[str]) -> Dict[str, List[str]]:
        logger.debug("开始提取简历章节...")
        
        sections = defaultdict(list)
        section_boundaries = []
        
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            if not line_stripped:
                continue
            line_lower = line_stripped.lower()
            
            for section_type, keywords in self.section_keywords.items():
                for keyword in keywords:
                    keyword_lower = keyword.lower()
                    
                    if keyword_lower == line_lower:
                        section_boundaries.append((i, section_type))
                        break
                    
                    if re.match(rf'^[\s•\d\-]*{re.escape(keyword_lower)}[\s：:]*$', line_lower):
                        section_boundaries.append((i, section_type))
                        break
                    
                    if re.search(rf'^[\d\-•\s]*【{re.escape(keyword)}】', line_stripped):
                        section_boundaries.append((i, section_type))
                        break
                    
                    if re.search(rf'^[\d\-•\s]*\[{re.escape(keyword)}\]', line_stripped):
                        section_boundaries.append((i, section_type))
                        break
                    
                    if re.search(rf'^[\d\-•\s]*{re.escape(keyword_lower)}\s*[-:：]', line_lower):
                        section_boundaries.append((i, section_type))
                        break
        
        section_boundaries = sorted(section_boundaries, key=lambda x: x[0])
        section_boundaries = [(i, t) for i, t in section_boundaries if i < len(lines)]
        
        if not section_boundaries:
            logger.warning("未能识别到明确的章节划分，使用全文搜索模式")
            return self._extract_sections_by_keywords(text, lines)
        
        logger.info(f"识别到 {len(section_boundaries)} 个章节边界: {section_boundaries}")
        
        for idx, (start_line, section_type) in enumerate(section_boundaries):
            if idx + 1 < len(section_boundaries):
                end_line = section_boundaries[idx + 1][0]
            else:
                end_line = len(lines)
            
            section_content = '\n'.join(lines[start_line + 1:end_line]).strip()
            
            if section_content:
                sections[section_type].append(section_content)
        
        return dict(sections)
    
    def _extract_sections_by_keywords(self, text: str, lines: List[str]) -> Dict[str, List[str]]:
        sections = defaultdict(list)
        
        for section_type, keywords in self.section_keywords.items():
            contents = []
            
            for i, line in enumerate(lines):
                line_lower = line.lower()
                
                for keyword in keywords:
                    if keyword.lower() in line_lower:
                        context_lines = []
                        for j in range(i + 1, min(i + 20, len(lines))):
                            next_line = lines[j].strip()
                            if not next_line:
                                continue
                            
                            is_section_header = False
                            for st, ks in self.section_keywords.items():
                                if st != section_type:
                                    for k in ks:
                                        if k.lower() in next_line.lower():
                                            is_section_header = True
                                            break
                                if is_section_header:
                                    break
                            
                            if is_section_header:
                                break
                            
                            context_lines.append(next_line)
                        
                        if context_lines:
                            content = '\n'.join(context_lines)
                            if content not in contents:
                                contents.append(content)
                        break
            
            if contents:
                sections[section_type] = contents
        
        return dict(sections)
    
    def _validate_and_enhance(self, parsed_data: Dict[str, Any], text: str, lines: List[str]) -> Dict[str, Any]:
        logger.debug("开始验证和增强解析结果...")
        
        validation = {
            'name': bool(parsed_data.get('name')),
            'email': bool(parsed_data.get('email')),
            'phone': bool(parsed_data.get('phone')),
            'skills': len(parsed_data.get('skills', [])) > 0,
            'education': len(parsed_data.get('education', [])) > 0,
            'experience': len(parsed_data.get('experience', [])) > 0
        }
        
        success_count = sum(validation.values())
        total_fields = len(validation)
        
        logger.info(f"解析验证结果: {success_count}/{total_fields} 字段成功提取")
        
        if not validation['skills'] and success_count > 0:
            logger.warning("技能提取失败，尝试备用策略...")
            parsed_data['skills'] = self._backup_skill_extraction(text)
        
        if not validation['education'] and success_count > 0:
            logger.warning("教育背景提取失败，尝试备用策略...")
            parsed_data['education'] = self._backup_education_extraction(text, lines)
        
        if not validation['experience'] and success_count > 0:
            logger.warning("工作经验提取失败，尝试备用策略...")
            parsed_data['experience'] = self._backup_experience_extraction(text, lines)
        
        parsed_data['_validation'] = validation
        parsed_data['_parse_quality'] = round(success_count / total_fields * 100, 2)
        
        if success_count == total_fields:
            self.parse_stats['successful'] += 1
        elif success_count >= total_fields * 0.5:
            self.parse_stats['partial_success'] += 1
        else:
            self.parse_stats['failed'] += 1
        
        self.parse_stats['total_parsed'] += 1
        
        return parsed_data
    
    def _backup_skill_extraction(self, text: str) -> List[str]:
        skills = set()
        text_lower = text.lower()
        
        common_skills = [
            'python', 'java', 'javascript', 'react', 'vue', 'node.js', 'mysql',
            'mongodb', 'redis', 'docker', 'kubernetes', 'git', 'linux',
            '机器学习', '深度学习', '数据分析', 'sql', 'html', 'css',
            'spring', 'django', 'flask', 'express', 'angular', 'typescript',
            'aws', 'azure', 'devops', 'ci/cd', '微服务', 'restful', 'api'
        ]
        
        for skill in common_skills:
            if skill in text_lower:
                skills.add(self._normalize_skill(skill))
        
        patterns = [
            r'熟练掌握\s*([\w\s+#.]+?)(?:[，。；\n]|$)',
            r'熟悉\s*([\w\s+#.]+?)(?:[，。；\n]|$)',
            r'了解\s*([\w\s+#.]+?)(?:[，。；\n]|$)',
            r'使用\s*([\w\s+#.]+?)(?:[，。；\n]|$)',
            r'Proficient\s+in\s+([\w\s+#.]+?)(?:[,.;\n]|$)',
            r'Experience\s+with\s+([\w\s+#.]+?)(?:[,.;\n]|$)',
            r'Skills:\s*([\w\s+#.,-]+?)(?:\n\n|$)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, str):
                    parts = re.split(r'[,，、\s]+', match.strip())
                    for part in parts:
                        part = part.strip()
                        if part and len(part) >= 2:
                            for skill in self.skill_keywords:
                                if skill.lower() in part.lower():
                                    skills.add(self._normalize_skill(skill))
        
        return sorted(list(skills))
    
    def _backup_education_extraction(self, text: str, lines: List[str]) -> List[Dict[str, Any]]:
        entries = []
        
        patterns = [
            r'(\d{4})\s*[-~至]\s*(\d{4}|至今)\s*[于在]?\s*([^，。；\n]{4,30}?(?:大学|学院|学校|university|college)[^，。；\n]{0,20})',
            r'([^，。；\n]{4,30}?(?:大学|学院|学校|university|college)[^，。；\n]{0,20})\s*[,，\s]*(\d{4})\s*[-~至]\s*(\d{4}|至今)',
            r'(本科|硕士|博士|专科)\s*[，。\s]*([^，。；\n]{4,30}?(?:大学|学院|学校)[^，。；\n]{0,20})',
            r'([^，。；\n]{4,30}?(?:大学|学院|学校)[^，。；\n]{0,20})\s*[,，\s]*(本科|硕士|博士|专科)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                entry = {}
                if len(match) >= 3:
                    entry['period'] = f"{match[0]} - {match[1]}"
                    entry['school'] = match[2].strip()
                elif len(match) == 2:
                    if re.match(r'\d{4}', match[0]):
                        entry['period'] = f"{match[0]} - {match[1]}"
                    else:
                        entry['school'] = match[0].strip()
                        entry['degree'] = self._normalize_degree(match[1])
                
                if entry:
                    entries.append(entry)
        
        return entries
    
    def _backup_experience_extraction(self, text: str, lines: List[str]) -> List[Dict[str, Any]]:
        entries = []
        
        patterns = [
            r'(\d{4})\s*[-~至]\s*(\d{4}|至今)\s*[,，\s]*([^，。；\n]{4,40}?(?:公司|企业|集团|科技|软件|互联网|inc|corp|ltd)[^，。；\n]{0,30})',
            r'([^，。；\n]{4,40}?(?:公司|企业|集团|科技|软件|互联网|inc|corp|ltd)[^，。；\n]{0,30})\s*[,，\s]*(\d{4})\s*[-~至]\s*(\d{4}|至今)',
            r'([^，。；\n]{2,30}?(?:工程师|经理|主管|开发|设计师|engineer|manager|developer)[^，。；\n]{0,20})\s*[,，\s]*([^，。；\n]{4,40}?(?:公司|企业)[^，。；\n]{0,30})'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                entry = {}
                if len(match) >= 3:
                    entry['period'] = f"{match[0]} - {match[1]}"
                    entry['company'] = match[2].strip()
                elif len(match) == 2:
                    if re.match(r'\d{4}', match[0]):
                        entry['period'] = f"{match[0]} - {match[1]}"
                    else:
                        entry['position'] = match[0].strip()
                        entry['company'] = match[1].strip()
                
                if entry:
                    entries.append(entry)
        
        return entries
    
    def parse_resume(self, file_path: str) -> Dict[str, Any]:
        logger.info(f"开始解析简历: {file_path}")
        
        try:
            text = self._extract_text_from_file(file_path)
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            
            if not text or not lines:
                raise ValueError("无法从文件中提取有效文本")
            
            logger.info(f"简历文本提取成功，共 {len(lines)} 行，{len(text)} 字符")
            
            sections = self._extract_sections(text, lines)
            
            parsed_data = {
                'name': self._extract_name(text, lines),
                'email': self._extract_email(text),
                'phone': self._extract_phone(text),
                'skills': self._extract_skills(text, sections),
                'education': self._extract_education(text, sections, lines),
                'experience': self._extract_experience(text, sections, lines),
                'raw_text': text,
                '_sections_found': list(sections.keys()),
                '_total_lines': len(lines),
                '_text_length': len(text),
                '_tables_processed': self.parse_stats.get('tables_processed', 0),
                '_ocr_used': self.parse_stats.get('ocr_used', 0),
                '_qr_found': self.parse_stats.get('qr_found', 0),
                'parsed_at': datetime.now().isoformat()
            }
            
            parsed_data = self._validate_and_enhance(parsed_data, text, lines)
            
            logger.info(f"简历解析完成，质量评分: {parsed_data.get('_parse_quality', 0)}%")
            
            return parsed_data
            
        except Exception as e:
            logger.error(f"简历解析失败: {str(e)}", exc_info=True)
            self.parse_stats['failed'] += 1
            
            return {
                'name': None,
                'email': None,
                'phone': None,
                'skills': [],
                'education': [],
                'experience': [],
                'raw_text': '',
                '_error': str(e),
                '_parse_quality': 0,
                'parsed_at': datetime.now().isoformat()
            }
    
    def get_parse_statistics(self) -> Dict[str, Any]:
        return {
            **self.parse_stats,
            'success_rate': round(
                self.parse_stats['successful'] / self.parse_stats['total_parsed'] * 100, 2
            ) if self.parse_stats['total_parsed'] > 0 else 0
        }


ResumeParser = AdvancedResumeParser