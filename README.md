# 智能招聘平台 - 简历自动解析与职位匹配系统

基于 **Python + Elasticsearch + React** 技术栈构建的智能招聘平台，实现简历自动解析、职位智能匹配和候选人推荐功能。

## 功能特性

### 1. 简历自动解析
- 支持 **PDF、Word (doc/docx)、TXT** 多种格式简历上传
- 基于 **NLP (spaCy)** 智能提取关键信息：
  - 基本信息：姓名、邮箱、电话
  - 技能标签：Python、Java、JavaScript、React、Vue 等
  - 教育背景：学校、学位、专业、时间段
  - 工作经验：公司、职位、工作描述、时间段

### 2. 智能职位匹配
- 基于 **Elasticsearch** 全文检索引擎
- 多维度匹配算法：
  - 技能匹配（权重 50%）
  - 经验匹配（权重 35%）
  - 教育背景匹配（权重 15%）
- 支持按匹配度排序，推荐最佳候选人

### 3. 一键面试邀请
- 支持自定义面试时间、地点
- 自动生成精美的 HTML 格式邮件模板
- 支持真实邮件发送（需配置 SMTP 服务器）
- 模拟发送模式（便于测试）

### 4. 完整的管理界面
- 简历上传与解析界面
- 简历列表管理（搜索、筛选、详情查看
- 职位发布与管理
- 智能匹配界面
- 面试邀请发送界面

## 项目结构

```
Python-Elasticsearch-React/
├── backend/                    # 后端 Python 项目
│   ├── app.py                    # Flask 主应用
│   ├── resume_parser.py         # 简历解析器
│   ├── elasticsearch_client.py   # Elasticsearch 客户端
│   ├── job_matcher.py            # 职位匹配算法
│   ├── interview_invitation.py   # 面试邀请发送
│   ├── requirements.txt          # Python 依赖
│   ├── .env.example              # 环境变量示例
│   └── uploads/                  # 上传文件存储目录
│
├── frontend/                   # 前端 React 项目
│   ├── public/
│   │   └── index.html
│   ├── src/
│   │   ├── components/          # React 组件
│   │   │   ├── ResumeUpload.js          # 简历上传组件
│   │   │   ├── ResumeList.js           # 简历列表组件
│   │   │   ├── JobList.js              # 职位列表组件
│   │   │   ├── JobForm.js              # 职位表单组件
│   │   │   ├── CandidateMatcher.js     # 候选人匹配组件
│   │   │   └── InterviewInvitation.js # 面试邀请组件
│   │   ├── services/
│   │   │   └── api.js                  # API 服务封装
│   │   ├── App.js
│   │   └── index.js
│   ├── package.json
│   └── .env.example
│
└── README.md
```

## 技术栈

### 后端
- **Python 3.8+**
- **Flask 3.0** - Web 框架
- **Elasticsearch 8.x** - 搜索引擎
- **spaCy 3.7** - NLP 自然语言处理
- **PyPDF2** - PDF 文件解析
- **python-docx** - Word 文件解析

### 前端
- **React 18**
- **Ant Design 5** - UI 组件库
- **React Router 6** - 路由管理
- **Axios** - HTTP 客户端
- **Day.js** - 日期处理

## 快速开始

### 环境准备

1. **安装 Elasticsearch
   - 下载并安装 Elasticsearch 8.x
   - 确保 Elasticsearch 运行在 `localhost:9200`

2. **安装 Python 依赖**
```bash
cd backend
pip install -r requirements.txt
```

3. **下载 spaCy 模型**
```bash
python -m spacy download en_core_web_sm
```

4. **安装前端依赖**
```bash
cd frontend
npm install
```

### 配置

1. **后端配置**
```bash
cd backend
cp .env.example .env
# 编辑 .env 文件，配置 Elasticsearch 和 SMTP 信息
```

2. **前端配置**
```bash
cd frontend
cp .env.example .env
```

### 启动服务

1. **启动 Elasticsearch**
```bash
# Windows: 启动 Elasticsearch 服务
```

2. **启动后端服务**
```bash
cd backend
python app.py
```
后端服务将运行在 `http://localhost:5000`

3. **启动前端服务**
```bash
cd frontend
npm start
```
前端服务将运行在 `http://localhost:3000`

## API 接口

### 简历相关
- `POST /api/upload-resume` - 上传并解析简历
- `GET /api/resumes` - 获取所有简历列表
- `GET /api/resumes/<id>` - 获取单个简历详情
- `GET /api/search-candidates` - 搜索候选人

### 职位相关
- `POST /api/jobs` - 创建新职位
- `GET /api/jobs` - 获取所有职位列表
- `GET /api/jobs/<id>` - 获取单个职位详情
- `GET /api/jobs/<id>/match-candidates` - 为职位匹配候选人

### 面试邀请
- `POST /api/send-interview-invitation` - 发送面试邀请

## 简历解析支持的格式

- **PDF** (.pdf)
- **Word** (.doc, .docx)
- **纯文本** (.txt)

## 智能匹配算法说明

系统使用多维度评分算法：

1. **技能匹配 (50%)**
   - 对比候选人技能与职位要求技能
   - 支持模糊匹配和同义词识别

2. **经验匹配 (35%)**
   - 分析工作经验描述中的关键词
   - 匹配职位要求的技术栈

3. **教育背景匹配 (15%)**
   - 学历层次匹配（专科/本科/硕士/博士）
   - 专业相关性分析

最终匹配度 = 技能匹配 * 0.5 + 经验匹配 * 0.35 + 教育匹配 * 0.15

## 注意事项

1. **简历解析**
   - 简历格式越规范，解析效果越好
   - 建议使用标准格式的简历
   - 支持中英文简历均可解析

2. **Elasticsearch**
   - 首次运行会自动创建索引
   - 确保 Elasticsearch 服务正常运行

3. **邮件发送**
   - 默认使用模拟发送模式
   - 如需真实发送，请配置 SMTP 服务器
   - 支持 Gmail、QQ 邮箱、163 邮箱等

## 开发计划

- [ ] 支持更多简历格式（如图片 OCR）
- [ ] 增强 NLP 模型，支持更复杂的简历结构
- [ ] 添加用户权限管理
- [ ] 支持批量简历上传
- [ ] 职位推荐功能
- [ ] 面试日程管理
- [ ] 数据分析与报表功能

## 许可证

MIT License
