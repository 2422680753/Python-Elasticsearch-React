import React from 'react';
import {
  Form,
  Input,
  Select,
  InputNumber,
  Button,
  Card,
  Typography,
  message,
  Space,
  Row,
  Col
} from 'antd';
import {
  SaveOutlined,
  RollbackOutlined,
  PlusOutlined
} from '@ant-design/icons';
import { jobApi } from '../services/api';

const { Title, Text } = Typography;
const { TextArea } = Input;
const { Option } = Select;

function JobForm({ onClose, onSuccess }) {
  const [form] = Form.useForm();
  const [loading, setLoading] = React.useState(false);

  const onFinish = async (values) => {
    setLoading(true);
    try {
      const jobData = {
        ...values,
        skills_required: values.skills_required ? values.skills_required.join(', ') : ''
      };

      const response = await jobApi.create(jobData);
      message.success('职位发布成功！');
      
      if (onSuccess) {
        onSuccess(response.data);
      }
      
      form.resetFields();
    } catch (error) {
      console.error('发布职位失败:', error);
      message.error(error.response?.data?.error || '发布职位失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  const skillOptions = [
    'Python', 'Java', 'JavaScript', 'TypeScript', 'C++', 'C#', 'Go', 'Rust',
    'React', 'Vue', 'Angular', 'Next.js', 'Node.js', 'Express',
    'Django', 'Flask', 'Spring Boot', 'Laravel', 'Ruby on Rails',
    'MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'Elasticsearch',
    'Docker', 'Kubernetes', 'AWS', 'Azure', 'GCP',
    '机器学习', '深度学习', 'NLP', '计算机视觉',
    '数据分析', '大数据', 'Spark', 'Kafka',
    'DevOps', 'CI/CD', '微服务', '系统架构',
    '前端开发', '后端开发', '全栈开发', '移动开发',
    '测试开发', '自动化测试', '安全工程师'
  ];

  const educationOptions = [
    { value: '不限', label: '不限' },
    { value: '专科', label: '专科' },
    { value: '本科', label: '本科' },
    { value: '硕士', label: '硕士' },
    { value: '博士', label: '博士' }
  ];

  const experienceOptions = [
    { value: '不限', label: '不限' },
    { value: '应届生', label: '应届生' },
    { value: '1-3年', label: '1-3年' },
    { value: '3-5年', label: '3-5年' },
    { value: '5-10年', label: '5-10年' },
    { value: '10年以上', label: '10年以上' }
  ];

  return (
    <div>
      <Card>
        <Title level={3} style={{ marginBottom: 24 }}>
          <PlusOutlined style={{ marginRight: 8 }} />
          发布新职位
        </Title>

        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          initialValues={{
            education_required: '不限',
            experience_required: '不限'
          }}
        >
          <Row gutter={24}>
            <Col xs={24} md={12}>
              <Form.Item
                name="title"
                label="职位名称"
                rules={[{ required: true, message: '请输入职位名称' }]}
              >
                <Input placeholder="例如：高级Python开发工程师" size="large" />
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item
                name="company"
                label="公司名称"
                rules={[{ required: true, message: '请输入公司名称' }]}
              >
                <Input placeholder="例如：某某科技有限公司" size="large" />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={24}>
            <Col xs={24} md={8}>
              <Form.Item
                name="location"
                label="工作地点"
                rules={[{ required: true, message: '请输入工作地点' }]}
              >
                <Input placeholder="例如：北京市海淀区" />
              </Form.Item>
            </Col>
            <Col xs={24} md={8}>
              <Form.Item
                name="salary"
                label="薪资范围"
              >
                <Input placeholder="例如：25K-40K·14薪 或 面议" />
              </Form.Item>
            </Col>
            <Col xs={24} md={8}>
              <Form.Item
                name="education_required"
                label="学历要求"
              >
                <Select>
                  {educationOptions.map(option => (
                    <Option key={option.value} value={option.value}>
                      {option.label}
                    </Option>
                  ))}
                </Select>
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={24}>
            <Col xs={24} md={12}>
              <Form.Item
                name="experience_required"
                label="工作经验要求"
              >
                <Select>
                  {experienceOptions.map(option => (
                    <Option key={option.value} value={option.value}>
                      {option.label}
                    </Option>
                  ))}
                </Select>
              </Form.Item>
            </Col>
            <Col xs={24} md={12}>
              <Form.Item
                name="skills_required"
                label="要求技能"
                rules={[{ required: true, message: '请选择至少一项技能' }]}
              >
                <Select
                  mode="tags"
                  style={{ width: '100%' }}
                  placeholder="请选择或输入技能标签"
                  options={skillOptions.map(skill => ({ value: skill, label: skill }))}
                  tokenSeparators={[',']}
                />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item
            name="description"
            label="职位描述"
            rules={[{ required: true, message: '请输入职位描述' }]}
          >
            <TextArea
              rows={6}
              placeholder="请详细描述职位职责，例如：
1. 负责公司产品的后端开发和维护
2. 参与系统架构设计和技术方案评审
3. 与产品、前端团队紧密配合，确保项目按时交付
4. 优化系统性能，提升用户体验"
            />
          </Form.Item>

          <Form.Item
            name="requirements"
            label="任职要求"
            rules={[{ required: true, message: '请输入任职要求' }]}
          >
            <TextArea
              rows={6}
              placeholder="请详细描述任职要求，例如：
1. 本科及以上学历，计算机相关专业
2. 3年以上Python开发经验，熟悉Django/Flask等框架
3. 熟悉MySQL、MongoDB等数据库，了解数据库优化
4. 熟悉Docker、Kubernetes等容器化技术
5. 有良好的代码习惯和团队协作精神"
            />
          </Form.Item>

          <Form.Item style={{ marginTop: 32, marginBottom: 0 }}>
            <Space size="large">
              <Button
                type="primary"
                size="large"
                htmlType="submit"
                loading={loading}
                icon={<SaveOutlined />}
              >
                发布职位
              </Button>
              {onClose && (
                <Button
                  size="large"
                  onClick={onClose}
                  icon={<RollbackOutlined />}
                >
                  取消
                </Button>
              )}
            </Space>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
}

export default JobForm;
