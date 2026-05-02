import React, { useState } from 'react';
import { Routes, Route, Link } from 'react-router-dom';
import { Layout, Menu, theme, Typography, Button, Space } from 'antd';
import { 
  UploadOutlined, 
  FileTextOutlined, 
  BriefcaseOutlined, 
  TeamOutlined,
  SendOutlined,
  HomeOutlined
} from '@ant-design/icons';
import ResumeUpload from './components/ResumeUpload';
import ResumeList from './components/ResumeList';
import JobList from './components/JobList';
import JobForm from './components/JobForm';
import CandidateMatcher from './components/CandidateMatcher';
import InterviewInvitation from './components/InterviewInvitation';

const { Header, Sider, Content } = Layout;
const { Title } = Typography;

function App() {
  const [collapsed, setCollapsed] = useState(false);
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken();

  const menuItems = [
    {
      key: '/',
      icon: <HomeOutlined />,
      label: <Link to="/">首页</Link>,
    },
    {
      key: '/upload',
      icon: <UploadOutlined />,
      label: <Link to="/upload">简历上传</Link>,
    },
    {
      key: '/resumes',
      icon: <FileTextOutlined />,
      label: <Link to="/resumes">简历管理</Link>,
    },
    {
      key: '/jobs',
      icon: <BriefcaseOutlined />,
      label: <Link to="/jobs">职位管理</Link>,
    },
    {
      key: '/match',
      icon: <TeamOutlined />,
      label: <Link to="/match">智能匹配</Link>,
    },
    {
      key: '/invite',
      icon: <SendOutlined />,
      label: <Link to="/invite">面试邀请</Link>,
    },
  ];

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider 
        collapsible 
        collapsed={collapsed} 
        onCollapse={(value) => setCollapsed(value)}
        theme="light"
      >
        <div style={{ 
          height: 64, 
          margin: 16, 
          background: '#1890ff',
          borderRadius: borderRadiusLG,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: 'white',
          fontSize: collapsed ? 12 : 16,
          fontWeight: 'bold'
        }}>
          {collapsed ? '招聘' : '智能招聘平台'}
        </div>
        <Menu
          mode="inline"
          defaultSelectedKeys={['/']}
          items={menuItems}
          theme="light"
        />
      </Sider>
      <Layout>
        <Header style={{ 
          padding: '0 24px', 
          background: colorBgContainer,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)'
        }}>
          <Title level={4} style={{ margin: 0, color: '#1890ff' }}>
            简历自动解析与智能招聘系统
          </Title>
          <Space>
            <Button type="primary" icon={<UploadOutlined />}>
              批量上传
            </Button>
          </Space>
        </Header>
        <Content
          style={{
            margin: '24px 16px',
            padding: 24,
            background: colorBgContainer,
            borderRadius: borderRadiusLG,
            minHeight: 280,
          }}
        >
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/upload" element={<ResumeUpload />} />
            <Route path="/resumes" element={<ResumeList />} />
            <Route path="/jobs" element={<JobPage />} />
            <Route path="/match" element={<CandidateMatcher />} />
            <Route path="/invite" element={<InterviewInvitation />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}

function HomePage() {
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken();

  return (
    <div>
      <Title level={2}>欢迎使用智能招聘平台</Title>
      <p style={{ fontSize: 16, marginBottom: 32 }}>
        基于 AI 算法的智能招聘平台，实现简历自动解析、职位智能匹配和候选人推荐
      </p>

      <div style={{ 
        display: 'grid', 
        gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', 
        gap: 24 
      }}>
        <div style={{
          padding: 24,
          background: colorBgContainer,
          borderRadius: borderRadiusLG,
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
          border: '1px solid #f0f0f0'
        }}>
          <UploadOutlined style={{ fontSize: 48, color: '#1890ff' }} />
          <Title level={4} style={{ marginTop: 16 }}>简历自动解析</Title>
          <p>支持 PDF、Word、TXT 格式简历上传，自动提取技能、经验和教育背景等关键信息</p>
          <Link to="/upload">
            <Button type="primary">立即使用</Button>
          </Link>
        </div>

        <div style={{
          padding: 24,
          background: colorBgContainer,
          borderRadius: borderRadiusLG,
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
          border: '1px solid #f0f0f0'
        }}>
          <TeamOutlined style={{ fontSize: 48, color: '#52c41a' }} />
          <Title level={4} style={{ marginTop: 16 }}>智能职位匹配</Title>
          <p>基于 Elasticsearch 的全文检索和相似度算法，为职位推荐最匹配的候选人</p>
          <Link to="/match">
            <Button type="primary" ghost>开始匹配</Button>
          </Link>
        </div>

        <div style={{
          padding: 24,
          background: colorBgContainer,
          borderRadius: borderRadiusLG,
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
          border: '1px solid #f0f0f0'
        }}>
          <SendOutlined style={{ fontSize: 48, color: '#faad14' }} />
          <Title level={4} style={{ marginTop: 16 }}>一键面试邀请</Title>
          <p>为匹配的候选人一键发送面试邀请邮件，支持自定义时间和地点</p>
          <Link to="/invite">
            <Button type="primary" danger>发送邀请</Button>
          </Link>
        </div>
      </div>

      <div style={{ marginTop: 48 }}>
        <Title level={3}>系统功能概览</Title>
        <div style={{ 
          display: 'grid', 
          gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', 
          gap: 16,
          marginTop: 16
        }}>
          {[
            { title: '多格式支持', desc: 'PDF、DOCX、TXT 格式简历解析' },
            { title: 'NLP 智能提取', desc: '自动识别技能、经验、教育背景' },
            { title: '全文检索', desc: '基于 Elasticsearch 的高性能搜索' },
            { title: '智能匹配', desc: '多维度评分算法，精准推荐' },
            { title: '一键邀请', desc: '自动化面试邀请邮件发送' },
            { title: '双端管理', desc: '招聘方和求职者双端界面' },
          ].map((item, index) => (
            <div key={index} style={{
              padding: 16,
              border: '1px solid #e8e8e8',
              borderRadius: 8
            }}>
              <Title level={5} style={{ margin: 0 }}>{item.title}</Title>
              <p style={{ margin: '8px 0 0 0', color: '#666' }}>{item.desc}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function JobPage() {
  const [showForm, setShowForm] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  const handleJobCreated = () => {
    setShowForm(false);
    setRefreshKey(prev => prev + 1);
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={2} style={{ margin: 0 }}>职位管理</Title>
        <Button 
          type="primary" 
          size="large"
          onClick={() => setShowForm(true)}
        >
          发布新职位
        </Button>
      </div>

      {showForm && (
        <JobForm 
          onClose={() => setShowForm(false)}
          onSuccess={handleJobCreated}
        />
      )}

      <JobList key={refreshKey} />
    </div>
  );
}

export default App;
