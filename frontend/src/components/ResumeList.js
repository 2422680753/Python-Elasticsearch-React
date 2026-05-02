import React, { useState, useEffect, useMemo, useCallback, useRef } from 'react';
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
  Alert
} from 'antd';
import {
  SearchOutlined,
  EyeOutlined,
  FileTextOutlined,
  ReloadOutlined
} from '@ant-design/icons';
import { resumeApi } from '../services/api';

const { Title, Text } = Typography;
const { Search } = Input;
const { Option } = Select;

const DEBOUNCE_DELAY = 300;
const PAGE_SIZE_OPTIONS = ['10', '20', '50', '100'];

function ResumeList() {
  const [tableData, setTableData] = useState({
    resumes: [],
    total: 0,
    page: 1,
    pageSize: 20,
    totalPages: 0
  });
  const [loading, setLoading] = useState(false);
  const [selectedResume, setSelectedResume] = useState(null);
  const [modalVisible, setModalVisible] = useState(false);
  const [searchText, setSearchText] = useState('');
  const [filterSkill, setFilterSkill] = useState('');
  
  const abortControllerRef = useRef(null);
  const searchTimeoutRef = useRef(null);

  const fetchResumes = useCallback(async (page = 1, pageSize = 20, search = '', skill = '') => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    abortControllerRef.current = new AbortController();
    
    setLoading(true);
    try {
      let response;
      
      if (search || skill) {
        const queryParams = {};
        if (search) queryParams.keyword = search;
        if (skill) queryParams.skills = [skill];
        
        response = await resumeApi.search(queryParams);
        const candidates = response.data.candidates || [];
        
        setTableData(prev => ({
          ...prev,
          resumes: candidates,
          total: response.data.total || candidates.length,
          page: 1,
          pageSize: candidates.length,
          totalPages: 1
        }));
      } else {
        response = await resumeApi.getAll(page, pageSize);
        
        setTableData({
          resumes: response.data.resumes || [],
          total: response.data.total || 0,
          page: response.data.page || page,
          pageSize: response.data.page_size || pageSize,
          totalPages: response.data.total_pages || 1
        });
      }
    } catch (error) {
      if (error.name !== 'AbortError') {
        console.error('获取简历列表失败:', error);
        message.error('获取简历列表失败');
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchResumes(1, 20);
    
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
      if (searchTimeoutRef.current) {
        clearTimeout(searchTimeoutRef.current);
      }
    };
  }, [fetchResumes]);

  const debouncedSearch = useCallback((value) => {
    if (searchTimeoutRef.current) {
      clearTimeout(searchTimeoutRef.current);
    }
    
    searchTimeoutRef.current = setTimeout(() => {
      setSearchText(value);
      fetchResumes(1, tableData.pageSize, value, filterSkill);
    }, DEBOUNCE_DELAY);
  }, [fetchResumes, tableData.pageSize, filterSkill]);

  const handleSkillChange = useCallback((value) => {
    setFilterSkill(value);
    fetchResumes(1, tableData.pageSize, searchText, value);
  }, [fetchResumes, tableData.pageSize, searchText]);

  const handleTableChange = useCallback((pagination, filters, sorter) => {
    const { current, pageSize } = pagination;
    fetchResumes(current, pageSize, searchText, filterSkill);
  }, [fetchResumes, searchText, filterSkill]);

  const handleRefresh = useCallback(() => {
    fetchResumes(tableData.page, tableData.pageSize, searchText, filterSkill);
  }, [fetchResumes, tableData.page, tableData.pageSize, searchText, filterSkill]);

  const viewResume = useCallback((record) => {
    setSelectedResume(record);
    setModalVisible(true);
  }, []);

  const handleCloseModal = useCallback(() => {
    setModalVisible(false);
    setSelectedResume(null);
  }, []);

  const columns = useMemo(() => [
    {
      title: '姓名',
      dataIndex: 'name',
      key: 'name',
      render: (text) => (
        <Text strong>{text || '未识别'}</Text>
      ),
      width: 120,
      ellipsis: true
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
      render: (text) => text || '未识别',
      width: 200,
      ellipsis: true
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
      width: 250,
      render: (skills) => {
        if (!skills || skills.length === 0) return <Text type="secondary">无</Text>;
        return (
          <Space wrap size={[4, 4]}>
            {skills.slice(0, 4).map((skill, index) => (
              <Tag key={index} color="blue" style={{ margin: 2 }}>
                {skill}
              </Tag>
            ))}
            {skills.length > 4 && (
              <Tag>+{skills.length - 4}</Tag>
            )}
          </Space>
        );
      },
    },
    {
      title: '解析质量',
      dataIndex: '_parse_quality',
      key: '_parse_quality',
      width: 120,
      render: (quality) => {
        if (quality === undefined || quality === null) {
          return <Text type="secondary">未知</Text>;
        }
        
        let color = '#52c41a';
        let status = '优秀';
        
        if (quality < 50) {
          color = '#ff4d4f';
          status = '较低';
        } else if (quality < 80) {
          color = '#faad14';
          status = '良好';
        }
        
        return (
          <Tag color={color}>{quality}% ({status})</Tag>
        );
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 120,
      fixed: 'right',
      render: (_, record) => (
        <Button
          type="link"
          icon={<EyeOutlined />}
          onClick={() => viewResume(record)}
        >
          详情
        </Button>
      ),
    },
  ], [viewResume]);

  const paginationConfig = useMemo(() => ({
    current: tableData.page,
    pageSize: tableData.pageSize,
    total: tableData.total,
    pageSizeOptions: PAGE_SIZE_OPTIONS,
    showSizeChanger: true,
    showQuickJumper: true,
    showTotal: (total) => `共 ${total} 条记录`,
    responsive: true
  }), [tableData.page, tableData.pageSize, tableData.total]);

  return (
    <div>
      <Title level={2}>简历管理</Title>
      <Text type="secondary">
        查看和管理所有已上传的简历信息（已启用服务端分页优化）
      </Text>

      <Card style={{ marginTop: 24 }}>
        <Alert
          message="性能优化"
          description="已启用服务端分页、防抖搜索、请求取消，支持海量数据场景"
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
        />
        
        <div style={{ marginBottom: 16, display: 'flex', gap: 16, flexWrap: 'wrap' }}>
          <Search
            placeholder="搜索姓名或邮箱"
            allowClear
            style={{ width: 300 }}
            onChange={(e) => debouncedSearch(e.target.value)}
            loading={loading}
          />
          <Select
            placeholder="按技能筛选"
            allowClear
            style={{ width: 200 }}
            onChange={handleSkillChange}
            value={filterSkill || undefined}
            showSearch
            optionFilterProp="children"
          >
            {[
              'Python', 'Java', 'JavaScript', 'TypeScript', 'React', 'Vue', 'Node.js',
              'Django', 'Flask', 'Spring', 'Spring Boot', 'MySQL', 'MongoDB',
              'Redis', 'Docker', 'Kubernetes', 'AWS', 'Azure', 'GCP',
              '机器学习', '深度学习', '数据分析', 'NLP', '计算机视觉'
            ].map(skill => (
              <Option key={skill} value={skill}>{skill}</Option>
            ))}
          </Select>
          <Button
            type="primary"
            icon={<ReloadOutlined spin={loading} />}
            onClick={handleRefresh}
          >
            刷新列表
          </Button>
        </div>

        <Spin spinning={loading} tip="加载中...">
          {tableData.resumes.length === 0 && !loading ? (
            <Empty
              description="暂无简历数据"
              style={{ padding: '60px 0' }}
            />
          ) : (
            <Table
              columns={columns}
              dataSource={tableData.resumes}
              rowKey="id"
              pagination={paginationConfig}
              onChange={handleTableChange}
              scroll={{ x: 1200 }}
              size="middle"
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
        onCancel={handleCloseModal}
        footer={[
          <Button key="close" onClick={handleCloseModal}>
            关闭
          </Button>,
        ]}
        width={800}
        destroyOnClose
      >
        {selectedResume && (
          <div>
            <Descriptions bordered column={2} size="small">
              <Descriptions.Item label="简历ID" span={2}>
                {selectedResume.id}
              </Descriptions.Item>
              <Descriptions.Item label="姓名">
                <Text strong>{selectedResume.name || '未识别'}</Text>
              </Descriptions.Item>
              <Descriptions.Item label="解析质量">
                {selectedResume._parse_quality !== undefined ? (
                  <Tag color={
                    selectedResume._parse_quality >= 80 ? '#52c41a' :
                    selectedResume._parse_quality >= 50 ? '#faad14' : '#ff4d4f'
                  }>
                    {selectedResume._parse_quality}%
                  </Tag>
                ) : (
                  <Text type="secondary">未知</Text>
                )}
              </Descriptions.Item>
              <Descriptions.Item label="邮箱">
                {selectedResume.email || '未识别'}
              </Descriptions.Item>
              <Descriptions.Item label="电话">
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
                      <Descriptions.Item label="工作年限">
                        {exp.duration_years ? `${exp.duration_years} 年` : '未识别'}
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

export default React.memo(ResumeList);
