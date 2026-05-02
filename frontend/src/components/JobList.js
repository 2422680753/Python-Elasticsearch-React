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
  message,
  Popconfirm
} from 'antd';
import {
  SearchOutlined,
  EyeOutlined,
  TeamOutlined,
  DeleteOutlined,
  BriefcaseOutlined,
  PlusOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { jobApi } from '../services/api';

const { Title, Text } = Typography;
const { Search } = Input;
const { Option } = Select;

function JobList({ onAddJob }) {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedJob, setSelectedJob] = useState(null);
  const [modalVisible, setModalVisible] = useState(false);
  const [searchText, setSearchText] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    fetchJobs();
  }, []);

  const fetchJobs = async () => {
    setLoading(true);
    try {
      const response = await jobApi.getAll();
      setJobs(response.data.jobs || []);
    } catch (error) {
      console.error('获取职位列表失败:', error);
      message.error('获取职位列表失败');
    } finally {
      setLoading(false);
    }
  };

  const viewJob = (record) => {
    setSelectedJob(record);
    setModalVisible(true);
  };

  const goToMatch = (jobId) => {
    navigate(`/match?jobId=${jobId}`);
  };

  const filteredJobs = jobs.filter(job => {
    const matchesSearch = !searchText || 
      (job.title && job.title.toLowerCase().includes(searchText.toLowerCase())) ||
      (job.company && job.company.toLowerCase().includes(searchText.toLowerCase())) ||
      (job.location && job.location.toLowerCase().includes(searchText.toLowerCase()));
    
    return matchesSearch;
  });

  const columns = [
    {
      title: '职位名称',
      dataIndex: 'title',
      key: 'title',
      render: (text) => <Text strong>{text || '未填写'}</Text>,
      width: 200,
    },
    {
      title: '公司名称',
      dataIndex: 'company',
      key: 'company',
      render: (text) => text || '未填写',
      width: 180,
    },
    {
      title: '工作地点',
      dataIndex: 'location',
      key: 'location',
      render: (text) => text || '未填写',
      width: 150,
    },
    {
      title: '薪资范围',
      dataIndex: 'salary',
      key: 'salary',
      render: (text) => text || '面议',
      width: 150,
    },
    {
      title: '要求技能',
      dataIndex: 'skills_required',
      key: 'skills_required',
      render: (skills) => {
        if (!skills) return <Text type="secondary">未填写</Text>;
        const skillList = typeof skills === 'string' ? skills.split(',') : skills;
        return (
          <Space wrap size={[4, 4]}>
            {skillList.slice(0, 3).map((skill, index) => (
              <Tag key={index} color="green" style={{ margin: 2 }}>
                {skill.trim()}
              </Tag>
            ))}
            {skillList.length > 3 && (
              <Tag>+{skillList.length - 3}</Tag>
            )}
          </Space>
        );
      },
    },
    {
      title: '学历要求',
      dataIndex: 'education_required',
      key: 'education_required',
      render: (text) => text || '不限',
      width: 100,
    },
    {
      title: '操作',
      key: 'action',
      width: 220,
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            icon={<EyeOutlined />}
            onClick={() => viewJob(record)}
          >
            查看
          </Button>
          <Button
            type="primary"
            size="small"
            icon={<TeamOutlined />}
            onClick={() => goToMatch(record.id)}
          >
            匹配候选人
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card>
        <div style={{ marginBottom: 16, display: 'flex', gap: 16, flexWrap: 'wrap' }}>
          <Search
            placeholder="搜索职位名称、公司或地点"
            allowClear
            style={{ width: 350 }}
            onChange={(e) => setSearchText(e.target.value)}
          />
          <Button
            type="primary"
            icon={<SearchOutlined />}
            onClick={fetchJobs}
          >
            刷新列表
          </Button>
          {onAddJob && (
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={onAddJob}
            >
              发布新职位
            </Button>
          )}
        </div>

        <Spin spinning={loading}>
          {filteredJobs.length === 0 ? (
            <Empty
              description="暂无职位数据"
              style={{ padding: '60px 0' }}
            />
          ) : (
            <Table
              columns={columns}
              dataSource={filteredJobs}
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
            <BriefcaseOutlined style={{ marginRight: 8 }} />
            职位详情
          </span>
        }
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={[
          <Button key="match" type="primary" onClick={() => {
            setModalVisible(false);
            goToMatch(selectedJob.id);
          }}>
            <TeamOutlined /> 匹配候选人
          </Button>,
          <Button key="close" onClick={() => setModalVisible(false)}>
            关闭
          </Button>,
        ]}
        width={700}
      >
        {selectedJob && (
          <div>
            <Descriptions bordered column={2} size="small">
              <Descriptions.Item label="职位名称" span={2}>
                <Text strong style={{ fontSize: 16 }}>{selectedJob.title || '未填写'}</Text>
              </Descriptions.Item>
              <Descriptions.Item label="公司名称">
                {selectedJob.company || '未填写'}
              </Descriptions.Item>
              <Descriptions.Item label="工作地点">
                {selectedJob.location || '未填写'}
              </Descriptions.Item>
              <Descriptions.Item label="薪资范围">
                {selectedJob.salary || '面议'}
              </Descriptions.Item>
              <Descriptions.Item label="学历要求">
                {selectedJob.education_required || '不限'}
              </Descriptions.Item>
              <Descriptions.Item label="经验要求" span={2}>
                {selectedJob.experience_required || '不限'}
              </Descriptions.Item>
            </Descriptions>

            <div style={{ marginTop: 24 }}>
              <Title level={5}>要求技能</Title>
              {selectedJob.skills_required ? (
                <Space wrap size={[4, 4]}>
                  {(typeof selectedJob.skills_required === 'string' 
                    ? selectedJob.skills_required.split(',') 
                    : selectedJob.skills_required
                  ).map((skill, index) => (
                    <Tag key={index} color="green" style={{ margin: 2 }}>
                      {skill.trim()}
                    </Tag>
                  ))}
                </Space>
              ) : (
                <Text type="secondary">未填写</Text>
              )}
            </div>

            <div style={{ marginTop: 24 }}>
              <Title level={5}>职位描述</Title>
              <Card size="small">
                <Text>{selectedJob.description || '暂无描述'}</Text>
              </Card>
            </div>

            <div style={{ marginTop: 24 }}>
              <Title level={5}>任职要求</Title>
              <Card size="small">
                <Text>{selectedJob.requirements || '暂无要求'}</Text>
              </Card>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

export default JobList;
