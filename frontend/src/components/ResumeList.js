import React, { useState, useEffect } from 'react';
import {
  Table,
  Card,
  Tag,
  Button,
  Modal,
  Descriptions,
  Input,
  Select,
  Space,
  Typography,
  Empty,
  Spin,
  message
} from 'antd';
import {
  SearchOutlined,
  EyeOutlined,
  FileTextOutlined,
  UserOutlined
} from '@ant-design/icons';
import { resumeApi } from '../services/api';

const { Title, Text } = Typography;
const { Search } = Input;
const { Option } = Select;

function ResumeList() {
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedResume, setSelectedResume] = useState(null);
  const [modalVisible, setModalVisible] = useState(false);
  const [searchText, setSearchText] = useState('');
  const [filterSkill, setFilterSkill] = useState('');

  useEffect(() => {
    fetchResumes();
  }, []);

  const fetchResumes = async () => {
    setLoading(true);
    try {
      const response = await resumeApi.getAll();
      setResumes(response.data.resumes || []);
    } catch (error) {
      console.error('获取简历列表失败:', error);
      message.error('获取简历列表失败');
    } finally {
      setLoading(false);
    }
  };

  const viewResume = (record) => {
    setSelectedResume(record);
    setModalVisible(true);
  };

  const filteredResumes = resumes.filter(resume => {
    const matchesSearch = !searchText || 
      (resume.name && resume.name.toLowerCase().includes(searchText.toLowerCase())) ||
      (resume.email && resume.email.toLowerCase().includes(searchText.toLowerCase()));
    
    const matchesSkill = !filterSkill ||
      (resume.skills && resume.skills.some(skill => 
        skill.toLowerCase().includes(filterSkill.toLowerCase())
      ));
    
    return matchesSearch && matchesSkill;
  });

  const columns = [
    {
      title: '姓名',
      dataIndex: 'name',
      key: 'name',
      render: (text) => text || '未识别',
      width: 120,
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
      render: (text) => text || '未识别',
      width: 200,
    },
    {
      title: '电话',
      dataIndex: 'phone',
      key: 'phone',
      render: (text) => text || '未识别',
      width: 130,
    },
    {
      title: '技能标签',
      dataIndex: 'skills',
      key: 'skills',
      render: (skills) => {
        if (!skills || skills.length === 0) return <Text type="secondary">无</Text>;
        return (
          <Space wrap size={[4, 4]}>
            {skills.slice(0, 5).map((skill, index) => (
              <Tag key={index} color="blue" style={{ margin: 2 }}>
                {skill}
              </Tag>
            ))}
            {skills.length > 5 && (
              <Tag>+{skills.length - 5}</Tag>
            )}
          </Space>
        );
      },
    },
    {
      title: '教育背景',
      dataIndex: 'education',
      key: 'education',
      render: (education) => {
        if (!education || education.length === 0) return <Text type="secondary">未识别</Text>;
        return (
          <Text>
            {education[0]?.school || education[0]?.description || '未识别'}
            {education.length > 1 && ` 等 ${education.length} 项`}
          </Text>
        );
      },
    },
    {
      title: '工作经验',
      dataIndex: 'experience',
      key: 'experience',
      render: (experience) => {
        if (!experience || experience.length === 0) return <Text type="secondary">未识别</Text>;
        return (
          <Text>
            {experience[0]?.company || experience[0]?.position || '未识别'}
            {experience.length > 1 && ` 等 ${experience.length} 项`}
          </Text>
        );
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 120,
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            icon={<EyeOutlined />}
            onClick={() => viewResume(record)}
          >
            查看详情
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Title level={2}>简历管理</Title>
      <Text type="secondary">
        查看和管理所有已上传的简历信息
      </Text>

      <Card style={{ marginTop: 24 }}>
        <div style={{ marginBottom: 16, display: 'flex', gap: 16, flexWrap: 'wrap' }}>
          <Search
            placeholder="搜索姓名或邮箱"
            allowClear
            style={{ width: 300 }}
            onChange={(e) => setSearchText(e.target.value)}
          />
          <Select
            placeholder="按技能筛选"
            allowClear
            style={{ width: 200 }}
            onChange={setFilterSkill}
          >
            {['Python', 'Java', 'JavaScript', 'React', 'Vue', 'Node.js', 'Django', 'Flask', 'Spring', 'MySQL', 'MongoDB', 'Docker', 'Kubernetes'].map(skill => (
              <Option key={skill} value={skill}>{skill}</Option>
            ))}
          </Select>
          <Button
            type="primary"
            icon={<SearchOutlined />}
            onClick={fetchResumes}
          >
            刷新列表
          </Button>
        </div>

        <Spin spinning={loading}>
          {filteredResumes.length === 0 ? (
            <Empty
              description="暂无简历数据"
              style={{ padding: '60px 0' }}
            />
          ) : (
            <Table
              columns={columns}
              dataSource={filteredResumes}
              rowKey="id"
              pagination={{
                pageSize: 10,
                showSizeChanger: true,
                showQuickJumper: true,
                showTotal: (total) => `共 ${total} 条记录`,
              }}
              scroll={{ x: 1200 }}
            />
          )}
        </Spin>
      </Card>

      <Modal
        title={
          <span>
            <FileTextOutlined style={{ marginRight: 8 }} />
            简历详情
          </span>
        }
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setModalVisible(false)}>
            关闭
          </Button>,
        ]}
        width={800}
      >
        {selectedResume && (
          <div>
            <Descriptions bordered column={2} size="small">
              <Descriptions.Item label="简历ID" span={2}>
                {selectedResume.id}
              </Descriptions.Item>
              <Descriptions.Item label="姓名">
                {selectedResume.name || '未识别'}
              </Descriptions.Item>
              <Descriptions.Item label="邮箱">
                {selectedResume.email || '未识别'}
              </Descriptions.Item>
              <Descriptions.Item label="电话" span={2}>
                {selectedResume.phone || '未识别'}
              </Descriptions.Item>
            </Descriptions>

            <div style={{ marginTop: 24 }}>
              <Title level={4}>技能标签</Title>
              {selectedResume.skills && selectedResume.skills.length > 0 ? (
                <Space wrap size={[4, 4]}>
                  {selectedResume.skills.map((skill, index) => (
                    <Tag key={index} color="blue" style={{ margin: 2 }}>
                      {skill}
                    </Tag>
                  ))}
                </Space>
              ) : (
                <Text type="secondary">未识别到技能信息</Text>
              )}
            </div>

            <div style={{ marginTop: 24 }}>
              <Title level={4}>教育背景</Title>
              {selectedResume.education && selectedResume.education.length > 0 ? (
                selectedResume.education.map((edu, index) => (
                  <Card key={index} size="small" style={{ marginTop: 8 }}>
                    <Descriptions size="small" column={2}>
                      <Descriptions.Item label="学校">
                        {edu.school || edu.description || '未识别'}
                      </Descriptions.Item>
                      <Descriptions.Item label="学位">
                        {edu.degree || '未识别'}
                      </Descriptions.Item>
                      <Descriptions.Item label="专业">
                        {edu.major || '未识别'}
                      </Descriptions.Item>
                      <Descriptions.Item label="时间段">
                        {edu.period || '未识别'}
                      </Descriptions.Item>
                    </Descriptions>
                  </Card>
                ))
              ) : (
                <Text type="secondary">未识别到教育背景信息</Text>
              )}
            </div>

            <div style={{ marginTop: 24 }}>
              <Title level={4}>工作经验</Title>
              {selectedResume.experience && selectedResume.experience.length > 0 ? (
                selectedResume.experience.map((exp, index) => (
                  <Card key={index} size="small" style={{ marginTop: 8 }}>
                    <Descriptions size="small" column={2}>
                      <Descriptions.Item label="公司">
                        {exp.company || '未识别'}
                      </Descriptions.Item>
                      <Descriptions.Item label="职位">
                        {exp.position || '未识别'}
                      </Descriptions.Item>
                      <Descriptions.Item label="时间段">
                        {exp.period || '未识别'}
                      </Descriptions.Item>
                      <Descriptions.Item label="工作描述" span={2}>
                        {exp.description || '未识别'}
                      </Descriptions.Item>
                    </Descriptions>
                  </Card>
                ))
              ) : (
                <Text type="secondary">未识别到工作经验信息</Text>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

export default ResumeList;
