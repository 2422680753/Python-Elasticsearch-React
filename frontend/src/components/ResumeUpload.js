import React, { useState } from 'react';
import { 
  Upload, 
  Button, 
  Card, 
  Descriptions, 
  Tag, 
  message, 
  Spin,
  Typography,
  Divider,
  List,
  Empty
} from 'antd';
import { 
  UploadOutlined, 
  FileTextOutlined, 
  CheckCircleOutlined,
  UserOutlined,
  MailOutlined,
  PhoneOutlined,
  StarOutlined
} from '@ant-design/icons';
import { resumeApi } from '../services/api';

const { Title, Text } = Typography;

function ResumeUpload() {
  const [uploading, setUploading] = useState(false);
  const [parsedData, setParsedData] = useState(null);
  const [fileList, setFileList] = useState([]);

  const uploadProps = {
    name: 'resume',
    multiple: false,
    fileList,
    beforeUpload: (file) => {
      const allowedTypes = [
        'application/pdf',
        'application/msword',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'text/plain'
      ];
      const allowedExtensions = ['.pdf', '.doc', '.docx', '.txt'];
      const fileExtension = '.' + file.name.split('.').pop().toLowerCase();
      
      if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(fileExtension)) {
        message.error('只支持 PDF、Word (doc/docx) 和 TXT 格式的文件！');
        return false;
      }
      
      const isLt10M = file.size / 1024 / 1024 < 10;
      if (!isLt10M) {
        message.error('文件大小不能超过 10MB！');
        return false;
      }
      
      setFileList([file]);
      return false;
    },
  };

  const handleUpload = async () => {
    if (fileList.length === 0) {
      message.warning('请先选择要上传的简历文件');
      return;
    }

    const formData = new FormData();
    formData.append('resume', fileList[0]);

    setUploading(true);
    setParsedData(null);

    try {
      const response = await resumeApi.upload(formData);
      setParsedData(response.data.parsed_data);
      message.success('简历上传并解析成功！');
    } catch (error) {
      console.error('上传失败:', error);
      message.error(error.response?.data?.error || '简历解析失败，请重试');
    } finally {
      setUploading(false);
    }
  };

  const renderParsedData = () => {
    if (!parsedData) return null;

    return (
      <Card 
        title={
          <span>
            <CheckCircleOutlined style={{ color: '#52c41a', marginRight: 8 }} />
            解析结果
          </span>
        }
        style={{ marginTop: 24 }}
      >
        <Descriptions bordered column={2}>
          <Descriptions.Item label="姓名" span={1}>
            <Text strong>{parsedData.name || '未识别'}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="邮箱" span={1}>
            {parsedData.email || '未识别'}
          </Descriptions.Item>
          <Descriptions.Item label="电话" span={2}>
            {parsedData.phone || '未识别'}
          </Descriptions.Item>
        </Descriptions>

        <Divider />

        <Title level={4}>
          <StarOutlined style={{ color: '#1890ff' }} /> 技能标签
        </Title>
        {parsedData.skills && parsedData.skills.length > 0 ? (
          <div style={{ marginTop: 12 }}>
            {parsedData.skills.map((skill, index) => (
              <Tag 
                key={index} 
                color="blue"
                style={{ margin: 4, fontSize: 14, padding: '4px 12px' }}
              >
                {skill}
              </Tag>
            ))}
          </div>
        ) : (
          <Empty description="未识别到技能信息" style={{ marginTop: 12 }} />
        )}

        <Divider />

        <Title level={4}>
          <FileTextOutlined style={{ color: '#52c41a' }} /> 教育背景
        </Title>
        {parsedData.education && parsedData.education.length > 0 ? (
          <List
            grid={{ gutter: 16, column: 1 }}
            dataSource={parsedData.education}
            renderItem={(item, index) => (
              <List.Item>
                <Card size="small">
                  <Descriptions size="small" column={2}>
                    <Descriptions.Item label="学校">
                      {item.school || item.description || '未识别'}
                    </Descriptions.Item>
                    <Descriptions.Item label="学位">
                      {item.degree || '未识别'}
                    </Descriptions.Item>
                    <Descriptions.Item label="专业">
                      {item.major || '未识别'}
                    </Descriptions.Item>
                    <Descriptions.Item label="时间段">
                      {item.period || '未识别'}
                    </Descriptions.Item>
                  </Descriptions>
                </Card>
              </List.Item>
            )}
          />
        ) : (
          <Empty description="未识别到教育背景信息" style={{ marginTop: 12 }} />
        )}

        <Divider />

        <Title level={4}>
          <BriefcaseOutlined style={{ color: '#faad14' }} /> 工作经验
        </Title>
        {parsedData.experience && parsedData.experience.length > 0 ? (
          <List
            grid={{ gutter: 16, column: 1 }}
            dataSource={parsedData.experience}
            renderItem={(item, index) => (
              <List.Item>
                <Card size="small">
                  <Descriptions size="small" column={2}>
                    <Descriptions.Item label="公司">
                      {item.company || '未识别'}
                    </Descriptions.Item>
                    <Descriptions.Item label="职位">
                      {item.position || '未识别'}
                    </Descriptions.Item>
                    <Descriptions.Item label="时间段">
                      {item.period || '未识别'}
                    </Descriptions.Item>
                    <Descriptions.Item label="描述" span={2}>
                      {item.description || '未识别'}
                    </Descriptions.Item>
                  </Descriptions>
                </Card>
              </List.Item>
            )}
          />
        ) : (
          <Empty description="未识别到工作经验信息" style={{ marginTop: 12 }} />
        )}
      </Card>
    );
  };

  return (
    <div>
      <Title level={2}>简历上传与解析</Title>
      <Text type="secondary">
        支持上传 PDF、Word (doc/docx) 和 TXT 格式的简历文件，系统将自动解析并提取关键信息
      </Text>

      <Card style={{ marginTop: 24 }}>
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Upload.Dragger {...uploadProps}>
            <p className="ant-upload-drag-icon">
              <UploadOutlined style={{ fontSize: 48, color: '#1890ff' }} />
            </p>
            <p className="ant-upload-text">点击或拖拽简历文件到此处上传</p>
            <p className="ant-upload-hint">
              支持 PDF、Word (doc/docx)、TXT 格式，单个文件不超过 10MB
            </p>
          </Upload.Dragger>

          <div style={{ marginTop: 24 }}>
            <Button
              type="primary"
              size="large"
              icon={<UploadOutlined />}
              onClick={handleUpload}
              loading={uploading}
              disabled={fileList.length === 0}
            >
              开始解析
            </Button>
          </div>
        </div>
      </Card>

      <Spin spinning={uploading} tip="正在解析简历，请稍候...">
        {renderParsedData()}
      </Spin>
    </div>
  );
}

function BriefcaseOutlined(props) {
  return <span {...props}>💼</span>;
}

export default ResumeUpload;
