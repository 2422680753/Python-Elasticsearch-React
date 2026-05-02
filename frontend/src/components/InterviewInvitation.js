import React, { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import {
  Form,
  Input,
  Select,
  DatePicker,
  TimePicker,
  Button,
  Card,
  Typography,
  message,
  Space,
  Alert,
  Divider,
  Descriptions
} from 'antd';
import {
  SendOutlined,
  MailOutlined,
  UserOutlined,
  CalendarOutlined,
  ClockCircleOutlined,
  EnvironmentOutlined,
  BriefcaseOutlined
} from '@ant-design/icons';
import dayjs from 'dayjs';
import { interviewApi } from '../services/api';

const { Title, Text } = Typography;
const { TextArea } = Input;
const { Option } = Select;
const { RangePicker } = DatePicker;

function InterviewInvitation() {
  const location = useLocation();
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [sendResult, setSendResult] = useState(null);

  useEffect(() => {
    if (location.state) {
      const { candidate, job } = location.state;
      if (candidate) {
        form.setFieldsValue({
          candidate_name: candidate.name,
          candidate_email: candidate.email,
          candidate_phone: candidate.phone
        });
      }
      if (job) {
        form.setFieldsValue({
          job_title: job.title
        });
      }
    }
  }, [location.state, form]);

  const onFinish = async (values) => {
    setLoading(true);
    setSendResult(null);
    
    try {
      const interviewTime = `${values.interview_date.format('YYYY年MM月DD日')} ${values.interview_time.format('HH:mm')}`;
      
      const data = {
        candidate_email: values.candidate_email,
        candidate_name: values.candidate_name,
        job_title: values.job_title,
        interview_time: interviewTime,
        interview_location: values.interview_location
      };

      const response = await interviewApi.sendInvitation(data);
      
      setSendResult(response.data);
      message.success('面试邀请发送成功！');
      
    } catch (error) {
      console.error('发送面试邀请失败:', error);
      message.error(error.response?.data?.error || '发送面试邀请失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  const interviewLocationOptions = [
    { value: '线上视频面试', label: '线上视频面试' },
    { value: '公司现场面试', label: '公司现场面试' },
    { value: '电话面试', label: '电话面试' }
  ];

  const commonJobTitles = [
    '高级Python开发工程师', 'Java开发工程师', '前端开发工程师',
    '全栈开发工程师', '测试开发工程师', '产品经理',
    '数据分析师', '算法工程师', '运维工程师',
    'UI/UX设计师', '项目经理', '架构师'
  ];

  return (
    <div>
      <Title level={2}>
        <SendOutlined style={{ marginRight: 8 }} />
        面试邀请
      </Title>
      <Text type="secondary">
        为候选人发送面试邀请邮件，支持自定义面试时间、地点和方式
      </Text>

      <Card style={{ marginTop: 24 }}>
        <Alert
          message="提示"
          description="当前为模拟发送模式，邮件不会真实发送。如需真实发送，请在后端配置 SMTP 服务器信息。"
          type="info"
          showIcon
          style={{ marginBottom: 24 }}
        />

        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          initialValues={{
            interview_location: '线上视频面试'
          }}
        >
          <Title level={4} style={{ marginBottom: 16 }}>
            <UserOutlined style={{ marginRight: 8 }} />
            候选人信息
          </Title>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 16 }}>
            <Form.Item
              name="candidate_name"
              label="候选人姓名"
              rules={[{ required: true, message: '请输入候选人姓名' }]}
            >
              <Input 
                placeholder="请输入候选人姓名" 
                size="large"
                prefix={<UserOutlined />}
              />
            </Form.Item>

            <Form.Item
              name="candidate_email"
              label="候选人邮箱"
              rules={[
                { required: true, message: '请输入候选人邮箱' },
                { type: 'email', message: '请输入有效的邮箱地址' }
              ]}
            >
              <Input 
                placeholder="请输入候选人邮箱" 
                size="large"
                prefix={<MailOutlined />}
              />
            </Form.Item>

            <Form.Item
              name="candidate_phone"
              label="联系电话"
            >
              <Input 
                placeholder="请输入联系电话" 
                size="large"
              />
            </Form.Item>
          </div>

          <Divider />

          <Title level={4} style={{ marginBottom: 16 }}>
            <BriefcaseOutlined style={{ marginRight: 8 }} />
            职位信息
          </Title>

          <Form.Item
            name="job_title"
            label="应聘职位"
            rules={[{ required: true, message: '请输入或选择应聘职位' }]}
          >
            <Select
              placeholder="请选择或输入应聘职位"
              size="large"
              showSearch
              allowClear
              options={commonJobTitles.map(title => ({ value: title, label: title }))}
              style={{ width: '100%' }}
            />
          </Form.Item>

          <Divider />

          <Title level={4} style={{ marginBottom: 16 }}>
            <CalendarOutlined style={{ marginRight: 8 }} />
            面试安排
          </Title>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: 16 }}>
            <Form.Item
              name="interview_date"
              label="面试日期"
              rules={[{ required: true, message: '请选择面试日期' }]}
            >
              <DatePicker
                size="large"
                style={{ width: '100%' }}
                placeholder="请选择面试日期"
                disabledDate={(current) => current && current < dayjs().startOf('day')}
                format="YYYY年MM月DD日"
              />
            </Form.Item>

            <Form.Item
              name="interview_time"
              label="面试时间"
              rules={[{ required: true, message: '请选择面试时间' }]}
            >
              <TimePicker
                size="large"
                style={{ width: '100%' }}
                placeholder="请选择面试时间"
                format="HH:mm"
                minuteStep={30}
              />
            </Form.Item>

            <Form.Item
              name="interview_location"
              label="面试方式"
              rules={[{ required: true, message: '请选择面试方式' }]}
            >
              <Select
                size="large"
                placeholder="请选择面试方式"
                options={interviewLocationOptions}
              />
            </Form.Item>
          </div>

          <Divider />

          <Form.Item style={{ marginTop: 24, marginBottom: 0 }}>
            <Space size="large">
              <Button
                type="primary"
                size="large"
                htmlType="submit"
                loading={loading}
                icon={<SendOutlined />}
              >
                发送面试邀请
              </Button>
              <Button
                size="large"
                onClick={() => {
                  form.resetFields();
                  setSendResult(null);
                }}
              >
                重置表单
              </Button>
            </Space>
          </Form.Item>
        </Form>

        {sendResult && (
          <div style={{ marginTop: 24 }}>
            <Alert
              message={sendResult.message}
              type="success"
              showIcon
              style={{ marginBottom: 16 }}
            />
            
            {sendResult.simulated && sendResult.email_preview && (
              <Card 
                title="邮件预览（模拟发送）" 
                size="small"
                style={{ marginTop: 16 }}
              >
                <Descriptions size="small" column={1}>
                  <Descriptions.Item label="收件人">
                    {sendResult.email_preview.recipient}
                  </Descriptions.Item>
                  <Descriptions.Item label="主题">
                    {sendResult.email_preview.subject}
                  </Descriptions.Item>
                  <Descriptions.Item label="内容预览">
                    <Text type="secondary">
                      {sendResult.email_preview.content_snippet}...
                    </Text>
                  </Descriptions.Item>
                </Descriptions>
              </Card>
            )}
          </div>
        )}
      </Card>

      <Card style={{ marginTop: 24 }}>
        <Title level={4}>邮件模板预览</Title>
        <Text type="secondary">
          系统将自动生成精美的 HTML 格式面试邀请邮件，包含以下内容：
        </Text>
        <ul style={{ marginTop: 16, color: '#666' }}>
          <li>候选人姓名尊称</li>
          <li>面试职位信息</li>
          <li>面试时间和地点安排</li>
          <li>确认参加和调整时间的按钮链接</li>
          <li>联系信息和温馨提示</li>
          <li>公司品牌信息</li>
        </ul>
      </Card>
    </div>
  );
}

export default InterviewInvitation;
