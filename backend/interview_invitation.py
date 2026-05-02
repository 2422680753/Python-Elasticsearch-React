import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

class InterviewInvitation:
    def __init__(self):
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.example.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', 587))
        self.smtp_user = os.getenv('SMTP_USER', 'your-email@example.com')
        self.smtp_password = os.getenv('SMTP_PASSWORD', 'your-password')
        self.sender_name = os.getenv('SENDER_NAME', '招聘团队')
        self.sender_email = os.getenv('SENDER_EMAIL', self.smtp_user)
        
        self.use_real_email = os.getenv('USE_REAL_EMAIL', 'false').lower() == 'true'
    
    def generate_invitation_content(self, candidate_name, job_title, interview_time, 
                                      interview_location, company_name='公司'):
        html_template = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>面试邀请 - {job_title}</title>
            <style>
                body {{
                    font-family: 'Microsoft YaHei', Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    background-color: #f5f5f5;
                    padding: 20px;
                }}
                .container {{
                    max-width: 600px;
                    margin: 0 auto;
                    background-color: #ffffff;
                    border-radius: 8px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    overflow: hidden;
                }}
                .header {{
                    background-color: #2563eb;
                    color: white;
                    padding: 30px 20px;
                    text-align: center;
                }}
                .header h1 {{
                    margin: 0;
                    font-size: 24px;
                    font-weight: 600;
                }}
                .header p {{
                    margin: 10px 0 0 0;
                    opacity: 0.9;
                    font-size: 14px;
                }}
                .content {{
                    padding: 30px 20px;
                }}
                .greeting {{
                    font-size: 18px;
                    margin-bottom: 20px;
                }}
                .greeting .name {{
                    font-weight: 600;
                    color: #2563eb;
                }}
                .message {{
                    margin-bottom: 25px;
                    color: #555;
                }}
                .details {{
                    background-color: #f8fafc;
                    border-radius: 6px;
                    padding: 20px;
                    margin-bottom: 25px;
                }}
                .details h3 {{
                    margin: 0 0 15px 0;
                    color: #1e293b;
                    font-size: 16px;
                }}
                .detail-item {{
                    display: flex;
                    margin-bottom: 12px;
                }}
                .detail-item:last-child {{
                    margin-bottom: 0;
                }}
                .detail-label {{
                    width: 80px;
                    font-weight: 600;
                    color: #64748b;
                }}
                .detail-value {{
                    flex: 1;
                    color: #334155;
                }}
                .buttons {{
                    display: flex;
                    gap: 15px;
                    margin-bottom: 25px;
                }}
                .btn {{
                    flex: 1;
                    padding: 12px 20px;
                    border-radius: 6px;
                    text-decoration: none;
                    text-align: center;
                    font-weight: 600;
                    transition: all 0.3s ease;
                }}
                .btn-primary {{
                    background-color: #2563eb;
                    color: white;
                }}
                .btn-primary:hover {{
                    background-color: #1d4ed8;
                }}
                .btn-secondary {{
                    background-color: #e2e8f0;
                    color: #475569;
                }}
                .btn-secondary:hover {{
                    background-color: #cbd5e1;
                }}
                .contact-info {{
                    background-color: #fef3c7;
                    border-radius: 6px;
                    padding: 15px;
                    margin-bottom: 25px;
                }}
                .contact-info p {{
                    margin: 5px 0;
                    color: #92400e;
                    font-size: 14px;
                }}
                .footer {{
                    background-color: #f8fafc;
                    padding: 20px;
                    text-align: center;
                    border-top: 1px solid #e2e8f0;
                }}
                .footer p {{
                    margin: 5px 0;
                    color: #64748b;
                    font-size: 12px;
                }}
                @media (max-width: 480px) {{
                    .buttons {{
                        flex-direction: column;
                    }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>面试邀请</h1>
                    <p>{company_name} 招聘团队</p>
                </div>
                
                <div class="content">
                    <div class="greeting">
                        尊敬的 <span class="name">{candidate_name}</span> 先生/女士：
                    </div>
                    
                    <div class="message">
                        <p>您好！非常感谢您对我们公司 <strong>{job_title}</strong> 职位的关注与申请。</p>
                        <p>经过初步筛选，我们认为您的背景和经验与该职位的要求非常匹配。我们诚挚地邀请您参加面试，进一步了解彼此。</p>
                    </div>
                    
                    <div class="details">
                        <h3>面试安排</h3>
                        <div class="detail-item">
                            <span class="detail-label">应聘职位：</span>
                            <span class="detail-value">{job_title}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-label">面试时间：</span>
                            <span class="detail-value">{interview_time}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-label">面试方式：</span>
                            <span class="detail-value">{interview_location}</span>
                        </div>
                    </div>
                    
                    <div class="buttons">
                        <a href="#" class="btn btn-primary">确认参加</a>
                        <a href="#" class="btn btn-secondary">调整时间</a>
                    </div>
                    
                    <div class="contact-info">
                        <p><strong>温馨提示：</strong></p>
                        <p>• 如选择线上面试，我们将在面试前1天发送会议链接到您的邮箱</p>
                        <p>• 如有任何问题，请随时联系我们的 HR 团队</p>
                        <p>• 联系方式：hr@example.com | 电话：010-12345678</p>
                    </div>
                    
                    <p style="color: #555;">
                        我们期待与您的交流！<br>
                        {company_name} 招聘团队<br>
                        {datetime.now().strftime('%Y年%m月%d日')}
                    </p>
                </div>
                
                <div class="footer">
                    <p>此邮件由系统自动发送，请勿直接回复。</p>
                    <p>如有疑问，请联系 HR 团队。</p>
                    <p>© 2024 {company_name}. All rights reserved.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        text_template = f"""
        面试邀请 - {job_title}
        
        尊敬的 {candidate_name} 先生/女士：
        
        您好！非常感谢您对我们公司 {job_title} 职位的关注与申请。
        
        经过初步筛选，我们认为您的背景和经验与该职位的要求非常匹配。我们诚挚地邀请您参加面试，进一步了解彼此。
        
        【面试安排】
        • 应聘职位：{job_title}
        • 面试时间：{interview_time}
        • 面试方式：{interview_location}
        
        【温馨提示】
        • 如选择线上面试，我们将在面试前1天发送会议链接到您的邮箱
        • 如有任何问题，请随时联系我们的 HR 团队
        • 联系方式：hr@example.com | 电话：010-12345678
        
        我们期待与您的交流！
        
        {company_name} 招聘团队
        {datetime.now().strftime('%Y年%m月%d日')}
        
        此邮件由系统自动发送，请勿直接回复。
        """
        
        return {
            'html': html_template,
            'text': text_template,
            'subject': f'面试邀请 - {job_title} ({candidate_name})'
        }
    
    def send_invitation(self, candidate_email, candidate_name, job_title, 
                        interview_time, interview_location='线上', 
                        company_name='公司'):
        content = self.generate_invitation_content(
            candidate_name,
            job_title,
            interview_time,
            interview_location,
            company_name
        )
        
        if self.use_real_email:
            return self._send_real_email(candidate_email, content, company_name)
        else:
            return self._simulate_send(candidate_email, content)
    
    def _send_real_email(self, to_email, content, company_name):
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = content['subject']
            msg['From'] = f'{self.sender_name} <{self.sender_email}>'
            msg['To'] = to_email
            
            msg.attach(MIMEText(content['text'], 'plain', 'utf-8'))
            msg.attach(MIMEText(content['html'], 'html', 'utf-8'))
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.ehlo()
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.sender_email, [to_email], msg.as_string())
            
            return {
                'success': True,
                'message': f'面试邀请邮件已发送至 {to_email}',
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'邮件发送失败: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }
    
    def _simulate_send(self, to_email, content):
        print(f"\n{'='*60}")
        print(f"模拟发送面试邀请邮件")
        print(f"{'='*60}")
        print(f"收件人: {to_email}")
        print(f"主题: {content['subject']}")
        print(f"\n--- 邮件内容预览 (文本格式) ---")
        print(content['text'][:500])
        print(f"{'='*60}\n")
        
        return {
            'success': True,
            'message': f'面试邀请邮件已模拟发送至 {to_email}',
            'simulated': True,
            'timestamp': datetime.now().isoformat(),
            'email_preview': {
                'subject': content['subject'],
                'recipient': to_email,
                'content_snippet': content['text'][:200]
            }
        }
