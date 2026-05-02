import React, { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Select,
  Card,
  Button,
  List,
  Tag,
  Progress,
  Descriptions,
  Typography,
  Empty,
  Spin,
  message,
  Space,
  Divider,
  Row,
  Col,
  Modal
} from 'antd';
import {
  TeamOutlined,
  BriefcaseOutlined,
  UserOutlined,
  StarOutlined,
  SendOutlined,
  ReloadOutlined,
  EyeOutlined
} from '@ant-design/icons';
import { jobApi, resumeApi } from '../services/api';

const { Title, Text } = Typography;
const { Option } = Select;

function CandidateMatcher() {
  const location = useLocation();
  const navigate = useNavigate();
  
  const [jobs, setJobs] = useState([]);
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [candidates, setCandidates] = useState([]);
  const [loading, setLoading] = useState(false);
  const [loadingJobs, setLoadingJobs] = useState(false);
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  
  const abortControllerRef = useRef(null);

  useEffect(() => {
    fetchJobs();
    
    const params = new URLSearchParams(location.search);
    const jobId = params.get('jobId');
    if (jobId) {
      setSelectedJobId(jobId);
    }
  }, [location.search]);

  useEffect(() => {
    if (selectedJobId) {
      matchCandidates(selectedJobId);
    }
  }, [selectedJobId]);

  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  const fetchJobs = useCallback(async () => {
    setLoadingJobs(true);
    try {
      const response = await jobApi.getAll();
      setJobs(response.data.jobs || []);
    } catch (error) {
      console.error('获取职位列表失败:', error);
      message.error('获取职位列表失败');
    } finally {
      setLoadingJobs(false);
    }
  }, []);

  const matchCandidates = useCallback(async (jobId) => {
    if (!jobId) return;
    
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    abortControllerRef.current = new AbortController();
    
    setLoading(true);
    setCandidates([]);
    try {
      const response = await jobApi.matchCandidates(jobId, 20);
      setCandidates(response.data.matches || []);
    } catch (error) {
      if (error.name !== 'AbortError') {
        console.error('匹配候选人失败:', error);
        message.error('匹配候选人失败');
      }
    } finally {
      setLoading(false);
    }
  }, []);

  const viewCandidateDetail = useCallback((candidate) => {
    setSelectedCandidate(candidate);
    setDetailModalVisible(true);
  }, []);

  const goToInvite = useCallback((candidate) => {
    const selectedJob = jobs.find(j => j.id === selectedJobId);
    navigate('/invite', {
      state: {
        candidate: {
          name: candidate.name,
          email: candidate.email,
          phone: candidate.phone
        },
        job: selectedJob ? { title: selectedJob.title } : null
      }
    });
  }, [jobs, selectedJobId, navigate]);

  const handleCloseModal = useCallback(() => {
    setDetailModalVisible(false);
    setSelectedCandidate(null);
  }, []);

  const handleJobChange = useCallback((value) => {
    setSelectedJobId(value);
  }, []);

  const handleReload = useCallback(() => {
    matchCandidates(selectedJobId);
  }, [matchCandidates, selectedJobId]);

  const getScoreColor = useCallback((score) => {
    if (score >= 80) return '#52c41a';
    if (score >= 60) return '#1890ff';
    if (score >= 40) return '#faad14';
    return '#ff4d4f';
  }, []);

  const getScoreStatus = useCallback((score) => {
    if (score >= 80) return '优秀';
    if (score >= 60) return '良好';
    if (score >= 40) return '一般';
    return '较低';
  }, []);

  const selectedJob = useMemo(() => {
    return jobs.find(j => j.id === selectedJobId);
  }, [jobs, selectedJobId]);

  const jobOptions = useMemo(() => {
    return jobs.map(job => ({
      value: job.id,
      label: `${job.title} - ${job.company}`
    }));
  }, [jobs]);

  const renderCandidateItem = useCallback((candidate, index) => {
    return (
      <List.Item>
        <Card
          hoverable
          size="small"
          title={
            <Space>
              <span style={{ 
                fontSize: 20, 
                fontWeight: 'bold',
                color: index < 3 ? '#faad14' : '#666'
              }}>
                #{index + 1}
              </span>
              <Text strong style={{ fontSize: 16 }}>
                {candidate.name || '未识别姓名'}
              </Text>
            </Space>
          }
          extra={
            <Tag color={getScoreColor(candidate.final_score)} style={{ fontSize: 14, padding: '4px 12px' }}>
              匹配度: {candidate.final_score}% ({getScoreStatus(candidate.final_score)})
            </Tag>
          }
        >
          <Progress
            percent={candidate.final_score}
            strokeColor={getScoreColor(candidate.final_score)}
            showInfo={false}
            style={{ marginBottom: 16 }}
          />

          <Descriptions size="small" column={1}>
            <Descriptions.Item label="邮箱">
              {candidate.email || '未识别'}
            </Descriptions.Item>
            <Descriptions.Item label="电话">
              {candidate.phone || '未识别'}
            </Descriptions.Item>
          </Descriptions>

          {candidate.skills && candidate.skills.length > 0 && (
            <div style={{ marginTop: 12 }}>
              <Text type="secondary" style={{ fontSize: 12 }}>技能：</Text>
              <div style={{ marginTop: 4 }}>
                <Space wrap size={[4, 4]}>
                  {candidate.skills.slice(0, 5).map((skill, i) => (
                    <Tag key={i} color="blue" style={{ margin: 2 }}>
                      {skill}
                    </Tag>
                  ))}
                  {candidate.skills.length > 5 && (
                    <Tag>+{candidate.skills.length - 5}</Tag>
                  )}
                </Space>
              </div>
            </div>
          )}

          {candidate.detailed_scores && (
            <div style={{ marginTop: 12 }}>
              <Text type="secondary" style={{ fontSize: 12 }}>细分维度：</Text>
              <Row gutter={8} style={{ marginTop: 4 }}>
                <Col span={8}>
                  <Text type="secondary" style={{ fontSize: 11 }}>
                    技能: {candidate.detailed_scores.skill_match}%
                  </Text>
                </Col>
                <Col span={8}>
                  <Text type="secondary" style={{ fontSize: 11 }}>
                    经验: {candidate.detailed_scores.experience_match}%
                  </Text>
                </Col>
                <Col span={8}>
                  <Text type="secondary" style={{ fontSize: 11 }}>
                    学历: {candidate.detailed_scores.education_match}%
                  </Text>
                </Col>
              </Row>
            </div>
          )}

          <Divider style={{ margin: '12px 0' }} />

          <Space>
            <Button
              type="link"
              size="small"
              icon={<EyeOutlined />}
              onClick={() => viewCandidateDetail(candidate)}
            >
              查看详情
            </Button>
            <Button
              type="primary"
              size="small"
              icon={<SendOutlined />}
              onClick={() => goToInvite(candidate)}
            >
              发送面试邀请
            </Button>
          </Space>
        </Card>
      </List.Item>
    );
  }, [getScoreColor, getScoreStatus, viewCandidateDetail, goToInvite]);

  return (
    <div>
      <Title level={2}>
        <TeamOutlined style={{ marginRight: 8 }} />
        智能候选人匹配
      </Title>
      <Text type="secondary">
        选择职位后，系统将根据技能、经验、教育背景等多维度智能匹配最适合的候选人
      </Text>

      <Card style={{ marginTop: 24 }}>
        <div style={{ marginBottom: 24 }}>
          <Title level={4} style={{ marginBottom: 16 }}>
            <BriefcaseOutlined style={{ marginRight: 8 }} />
            选择职位
          </Title>
          <Space size="large">
            <Select
              placeholder="请选择要匹配候选人的职位"
              style={{ width: 400 }}
              loading={loadingJobs}
              value={selectedJobId}
              onChange={handleJobChange}
              allowClear
              showSearch
              optionFilterProp="children"
              filterOption={(input, option) =>
                option?.children?.toLowerCase()?.includes(input.toLowerCase())
              }
            >
              {jobs.map(job => (
                <Option key={job.id} value={job.id}>
                  {job.title} - {job.company}
                </Option>
              ))}
            </Select>
            <Button
              type="primary"
              icon={<ReloadOutlined spin={loading} />}
              onClick={handleReload}
              disabled={!selectedJobId}
              loading={loading}
            >
              重新匹配
            </Button>
          </Space>
        </div>

        {selectedJob && (
          <Card size="small" style={{ marginBottom: 24, background: '#f6ffed', borderColor: '#b7eb8f' }}>
            <Descriptions size="small" column={4}>
              <Descriptions.Item label="职位名称">
                <Text strong>{selectedJob.title}</Text>
              </Descriptions.Item>
              <Descriptions.Item label="公司">
                {selectedJob.company}
              </Descriptions.Item>
              <Descriptions.Item label="地点">
                {selectedJob.location}
              </Descriptions.Item>
              <Descriptions.Item label="薪资">
                {selectedJob.salary || '面议'}
              </Descriptions.Item>
            </Descriptions>
            {selectedJob.skills_required && (
              <div style={{ marginTop: 8 }}>
                <Text type="secondary">要求技能：</Text>
                <Space wrap size={[4, 4]} style={{ marginLeft: 8 }}>
                  {(typeof selectedJob.skills_required === 'string' 
                    ? selectedJob.skills_required.split(',') 
                    : selectedJob.skills_required
                  ).map((skill, index) => (
                    <Tag key={index} color="green">
                      {skill.trim()}
                    </Tag>
                  ))}
                </Space>
              </div>
            )}
          </Card>
        )}

        <Divider />

        <Title level={4} style={{ marginBottom: 16 }}>
          <StarOutlined style={{ marginRight: 8, color: '#faad14' }} />
          匹配结果
        </Title>

        <Spin spinning={loading} tip="正在为职位匹配最佳候选人...">
          {!selectedJobId ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="请先选择一个职位"
              style={{ padding: '60px 0' }}
            />
          ) : candidates.length === 0 ? (
            <Empty
              description="未找到匹配的候选人"
              style={{ padding: '60px 0' }}
            />
          ) : (
            <List
              grid={{ gutter: 16, column: 1, xs: 1, sm: 1, md: 2, lg: 2, xl: 3 }}
              dataSource={candidates}
              renderItem={renderCandidateItem}
            />
          )}
        </Spin>
      </Card>

      <Modal
        title={
          <span>
            <UserOutlined style={{ marginRight: 8 }} />
            候选人详情
          </span>
        }
        open={detailModalVisible}
        onCancel={handleCloseModal}
        width={700}
        destroyOnClose
        footer={[
          <Button
            key="invite"
            type="primary"
            icon={<SendOutlined />}
            onClick={() => {
              handleCloseModal();
              goToInvite(selectedCandidate);
            }}
          >
            发送面试邀请
          </Button>,
          <Button key="close" onClick={handleCloseModal}>
            关闭
          </Button>,
        ]}
      >
        {selectedCandidate && (
          <div>
            <Descriptions bordered size="small" column={2}>
              <Descriptions.Item label="姓名">
                <Text strong>{selectedCandidate.name || '未识别'}</Text>
              </Descriptions.Item>
              <Descriptions.Item label="匹配度">
                <Tag color={getScoreColor(selectedCandidate.final_score)}>
                  {selectedCandidate.final_score}%
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="邮箱">
                {selectedCandidate.email || '未识别'}
              </Descriptions.Item>
              <Descriptions.Item label="电话">
                {selectedCandidate.phone || '未识别'}
              </Descriptions.Item>
            </Descriptions>

            <div style={{ marginTop: 24 }}>
              <Title level={5}>技能标签</Title>
              {selectedCandidate.skills && selectedCandidate.skills.length > 0 ? (
                <Space wrap size={[4, 4]}>
                  {selectedCandidate.skills.map((skill, i) => (
                    <Tag key={i} color="blue" style={{ margin: 2 }}>
                      {skill}
                    </Tag>
                  ))}
                </Space>
              ) : (
                <Text type="secondary">未识别到技能信息</Text>
              )}
            </div>

            <div style={{ marginTop: 24 }}>
              <Title level={5}>工作经验</Title>
              {selectedCandidate.experience && selectedCandidate.experience.length > 0 ? (
                selectedCandidate.experience.map((exp, index) => (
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
                      <Descriptions.Item label="描述" span={2}>
                        {exp.description || '未识别'}
                      </Descriptions.Item>
                    </Descriptions>
                  </Card>
                ))
              ) : (
                <Text type="secondary">未识别到工作经验</Text>
              )}
            </div>

            <div style={{ marginTop: 24 }}>
              <Title level={5}>教育背景</Title>
              {selectedCandidate.education && selectedCandidate.education.length > 0 ? (
                selectedCandidate.education.map((edu, index) => (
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
                <Text type="secondary">未识别到教育背景</Text>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

export default React.memo(CandidateMatcher);
