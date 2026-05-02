import React, { useState, lazy, Suspense, useMemo, useCallback } from 'react';
import { Routes, Route, Link, useLocation } from 'react-router-dom';
import { Layout, Menu, theme, Typography, Button, Space, Spin, Alert } from 'antd';
import { 
  UploadOutlined, 
  FileTextOutlined, 
  BriefcaseOutlined, 
  TeamOutlined,
  SendOutlined,
  HomeOutlined,
  LoadingOutlined
} from '@ant-design/icons';

const ResumeUpload = lazy(() => 
  import(/* webpackChunkName: "resume-upload" */ './components/ResumeUpload')
);
const ResumeList = lazy(() => 
  import(/* webpackChunkName: "resume-list" */ './components/ResumeList')
);
const JobList = lazy(() => 
  import(/* webpackChunkName: "job-list" */ './components/JobList')
);
const JobForm = lazy(() => 
  import(/* webpackChunkName: "job-form" */ './components/JobForm')
);
const CandidateMatcher = lazy(() => 
  import(/* webpackChunkName: "candidate-matcher" */ './components/CandidateMatcher')
);
const InterviewInvitation = lazy(() => 
  import(/* webpackChunkName: "interview-invitation" */ './components/InterviewInvitation')
);

const { Header, Sider, Content } = Layout;
const { Title, Text } = Typography;

const LoadingFallback = () => (
  <div style={{ 
    display: 'flex', 
    justifyContent: 'center', 
    alignItems: 'center', 
    minHeight: '400px',
    flexDirection: 'column',
    gap: '16px'
  }}>
    <Spin indicator={<LoadingOutlined style={{ fontSize: 48 }} spin />} />
    <Text type="secondary">页面加载中...</Text>
  </div>
);

function App() {
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken();

  const menuItems = useMemo(() => [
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
  ], []);

  const handleCollapse = useCallback((value) => {
    setCollapsed(value);
  }, []);

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider 
        collapsible 
        collapsed={collapsed} 
        onCollapse={handleCollapse}
        theme="light"
        width={220}
        breakpoint="lg"
        collapsedWidth="0"
      >
        <div style={{ 
          height: 64, 
          margin: 16, 
          background: 'linear-gradient(135deg, #1890ff 0%, #096dd9 100%)',
          borderRadius: borderRadiusLG,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: 'white',
          fontSize: collapsed ? 12 : 16,
          fontWeight: 'bold',
          boxShadow: '0 4px 12px rgba(24, 144, 255, 0.3)'
        }}>
          {collapsed ? '招聘' : '智能招聘平台'}
        </div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          theme="light"
          style={{ borderRight: 'none' }}
        />
      </Sider>
      <Layout>
        <Header style={{ 
          padding: '0 24px', 
          background: colorBgContainer,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
          position: 'sticky',
          top: 0,
          zIndex: 100
        }}>
          <Title level={4} style={{ margin: 0, color: '#1890ff' }}>
            简历自动解析与智能招聘系统
          </Title>
          <Space>
            <Alert
              message="性能优化版"
              description="已启用代码分割、懒加载、分页优化"
              type="success"
              showIcon
              size="small"
              style={{ border: 'none' }}
            />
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
          <Suspense fallback={<LoadingFallback />}>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/upload" element={<ResumeUpload />} />
              <Route path="/resumes" element={<ResumeList />} />
              <Route path="/jobs" element={<JobPage />} />
              <Route path="/match" element={<CandidateMatcher />} />
              <Route path="/invite" element={<InterviewInvitation />} />
            </Routes>
          </Suspense>
        </Content>
      </Layout>
    </Layout>
  );
}

function HomePage() {
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken();

  const featureCards = useMemo(() => [
    {
      icon: <UploadOutlined style={{ fontSize: 48, color: '#1890ff' }} />,
      title: '简历自动解析',
      desc: '支持 PDF、Word、TXT 格式简历上传，自动提取技能、经验和教育背景等关键信息',
      link: '/upload',
      buttonText: '立即使用',
      buttonType: 'primary'
    },
    {
      icon: <TeamOutlined style={{ fontSize: 48, color: '#52c41a' }} />,
      title: '智能职位匹配',
      desc: '基于 Elasticsearch 的全文检索和相似度算法，为职位推荐最匹配的候选人',
      link: '/match',
      buttonText: '开始匹配',
      buttonType: 'ghost'
    },
    {
      icon: <SendOutlined style={{ fontSize: 48, color: '#faad14' }} />,
      title: '一键面试邀请',
      desc: '为匹配的候选人一键发送面试邀请邮件，支持自定义时间和地点',
      link: '/invite',
      buttonText: '发送邀请',
      buttonType: 'danger'
    }
  ], []);

  const overviewItems = useMemo(() => [
    { title: '多格式支持', desc: 'PDF、DOCX、TXT 格式简历解析' },
    { title: 'NLP 智能提取', desc: '自动识别技能、经验、教育背景' },
    { title: '全文检索', desc: '基于 Elasticsearch 的高性能搜索' },
    { title: '智能匹配', desc: '多维度评分算法，精准推荐' },
    { title: '一键邀请', desc: '自动化面试邀请邮件发送' },
    { title: '双端管理', desc: '招聘方和求职者双端界面' }
  ], []);

  return (
    <div>
      <Title level={2}>欢迎使用智能招聘平台</Title>
      <p style={{ fontSize: 16, marginBottom: 32, color: '#666' }}>
        基于 AI 算法的智能招聘平台，实现简历自动解析、职位智能匹配和候选人推荐
      </p>

      <div style={{ 
        display: 'grid', 
        gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', 
        gap: 24 
      }}>
        {featureCards.map((card, index) => (
          <div 
            key={index}
            style={{
              padding: 24,
              background: colorBgContainer,
              borderRadius: borderRadiusLG,
              boxShadow: '0 2px 8px rgba(0,0,0,0.06)',
              border: '1px solid #f0f0f0',
              transition: 'all 0.3s ease',
              cursor: 'pointer'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.transform = 'translateY(-4px)';
              e.currentTarget.style.boxShadow = '0 8px 24px rgba(0,0,0,0.12)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.transform = 'translateY(0)';
              e.currentTarget.style.boxShadow = '0 2px 8px rgba(0,0,0,0.06)';
            }}
          >
            {card.icon}
            <Title level={4} style={{ marginTop: 16, marginBottom: 8 }}>{card.title}</Title>
            <p style={{ color: '#666', marginBottom: 16, lineHeight: 1.6 }}>{card.desc}</p>
            <Link to={card.link}>
              <Button type={card.buttonType}>
                {card.buttonText}
              </Button>
            </Link>
          </div>
        ))}
      </div>

      <div style={{ marginTop: 48 }}>
        <Title level={3}>系统功能概览</Title>
        <div style={{ 
          display: 'grid', 
          gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', 
          gap: 16,
          marginTop: 16
        }}>
          {overviewItems.map((item, index) => (
            <div key={index} style={{
              padding: 16,
              border: '1px solid #e8e8e8',
              borderRadius: 8,
              transition: 'all 0.3s ease'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.borderColor = '#1890ff';
              e.currentTarget.style.boxShadow = '0 2px 8px rgba(24, 144, 255, 0.15)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.borderColor = '#e8e8e8';
              e.currentTarget.style.boxShadow = 'none';
            }}
            >
              <Title level={5} style={{ margin: 0, color: '#1890ff' }}>{item.title}</Title>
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

  const handleJobCreated = useCallback(() => {
    setShowForm(false);
    setRefreshKey(prev => prev + 1);
  }, []);

  const handleClose = useCallback(() => {
    setShowForm(false);
  }, []);

  const handleAddJob = useCallback(() => {
    setShowForm(true);
  }, []);

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={2} style={{ margin: 0 }}>职位管理</Title>
        <Button 
          type="primary" 
          size="large"
          onClick={handleAddJob}
        >
          发布新职位
        </Button>
      </div>

      {showForm && (
        <Suspense fallback={<LoadingFallback />}>
          <JobForm 
            onClose={handleClose}
            onSuccess={handleJobCreated}
          />
        </Suspense>
      )}

      <Suspense fallback={<LoadingFallback />}>
        <JobList key={refreshKey} onAddJob={handleAddJob} />
      </Suspense>
    </div>
  );
}

export default React.memo(App);
