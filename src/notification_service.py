"""
Notification service for sending alerts via email and Slack.
"""

import logging
import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional

from config.settings import settings
from src.database import DatabaseHandler

logger = logging.getLogger(__name__)


class NotificationService:
    """Handles sending notifications via multiple channels."""
    
    def __init__(self):
        self.db = DatabaseHandler()
        logger.info("Notification Service initialized")
    
    def send_notifications(self, compliance_impact_id: int, 
                          impact_analysis: Dict, document_name: str,
                          change_summary: Optional[str] = None) -> None:
        """
        Send notifications to all relevant stakeholders.
        
        Args:
            compliance_impact_id: ID of the compliance impact record
            impact_analysis: Analysis results from the agent
            document_name: Name of the changed document
            change_summary: Optional summary of changes
        """
        impact_level = impact_analysis.get('impact_level', 'medium')
        
        # Determine which stakeholders to notify based on impact level
        if impact_level in ['critical', 'high']:
            # Notify all stakeholders for critical/high impact
            stakeholders = self.db.get_stakeholders(active_only=True)
        elif impact_level == 'medium':
            # Notify compliance team and affected departments
            stakeholders = self._filter_relevant_stakeholders(impact_analysis)
        else:
            # Low impact - just compliance team
            stakeholders = [s for s in self.db.get_stakeholders() 
                          if 'compliance' in s.get('department', '').lower()]
        
        # Send notifications via each channel
        for stakeholder in stakeholders:
            email = stakeholder.get('email')
            if email:
                self._send_email_notification(
                    compliance_impact_id, stakeholder, 
                    impact_analysis, document_name, change_summary
                )
        
        # Send Slack notification if configured and impact is high
        if settings.SLACK_WEBHOOK_URL and impact_level in ['critical', 'high']:
            self._send_slack_notification(
                compliance_impact_id, impact_analysis, 
                document_name, change_summary
            )
    
    def _filter_relevant_stakeholders(self, impact_analysis: Dict) -> List[Dict]:
        """Filter stakeholders based on impact analysis."""
        all_stakeholders = self.db.get_stakeholders(active_only=True)
        
        affected_departments = [d.lower() for d in impact_analysis.get('affected_departments', [])]
        
        relevant = []
        for stakeholder in all_stakeholders:
            dept = stakeholder.get('department', '').lower()
            # Include if department matches or if compliance team
            if dept in affected_departments or 'compliance' in dept:
                relevant.append(stakeholder)
        
        return relevant
    
    def _send_email_notification(self, compliance_impact_id: int, 
                                 stakeholder: Dict, impact_analysis: Dict,
                                 document_name: str, change_summary: Optional[str]) -> None:
        """Send email notification to a stakeholder."""
        if not all([settings.SMTP_SERVER, settings.SMTP_USERNAME, 
                   settings.SMTP_PASSWORD]):
            logger.warning("Email not configured, skipping email notification")
            return
        
        try:
            # Create email content
            subject = self._create_email_subject(impact_analysis, document_name)
            body = self._create_email_body(
                stakeholder, impact_analysis, document_name, change_summary
            )
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = settings.SMTP_USERNAME
            msg['To'] = stakeholder['email']
            msg['Subject'] = subject
            
            # Add HTML content
            html_part = MIMEText(body, 'html')
            msg.attach(html_part)
            
            # Send email
            with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
            
            # Log notification
            notification_id = self.db.insert_notification(
                compliance_impact_id, 'email', stakeholder['email'],
                subject, body
            )
            self.db.update_notification_status(notification_id, 'sent')
            
            logger.info(f"Email sent to {stakeholder['email']}")
            
        except Exception as e:
            logger.error(f"Error sending email to {stakeholder['email']}: {e}")
            notification_id = self.db.insert_notification(
                compliance_impact_id, 'email', stakeholder['email'],
                subject, body
            )
            self.db.update_notification_status(notification_id, 'failed', str(e))
    
    def _send_slack_notification(self, compliance_impact_id: int,
                                 impact_analysis: Dict, document_name: str,
                                 change_summary: Optional[str]) -> None:
        """Send Slack webhook notification."""
        try:
            impact_level = impact_analysis.get('impact_level', 'medium')
            
            # Create Slack message
            color = {
                'critical': '#ff0000',
                'high': '#ff6600',
                'medium': '#ffcc00',
                'low': '#00cc00'
            }.get(impact_level, '#cccccc')
            
            slack_message = {
                "attachments": [{
                    "color": color,
                    "title": f"🚨 Policy Change Alert: {document_name}",
                    "fields": [
                        {
                            "title": "Impact Level",
                            "value": impact_level.upper(),
                            "short": True
                        },
                        {
                            "title": "Affected Departments",
                            "value": ", ".join(impact_analysis.get('affected_departments', ['Unknown'])),
                            "short": True
                        },
                        {
                            "title": "Risk Assessment",
                            "value": impact_analysis.get('risk_assessment', 'N/A')[:200],
                            "short": False
                        }
                    ],
                    "footer": "Compliance Impact Agent",
                    "ts": None
                }]
            }
            
            if change_summary:
                slack_message["attachments"][0]["fields"].insert(0, {
                    "title": "Change Summary",
                    "value": change_summary[:300],
                    "short": False
                })
            
            # Send to Slack
            response = requests.post(
                settings.SLACK_WEBHOOK_URL,
                json=slack_message,
                timeout=10
            )
            response.raise_for_status()
            
            # Log notification
            notification_id = self.db.insert_notification(
                compliance_impact_id, 'slack', 'slack-channel',
                f"Policy Change: {document_name}", str(slack_message)
            )
            self.db.update_notification_status(notification_id, 'sent')
            
            logger.info("Slack notification sent")
            
        except Exception as e:
            logger.error(f"Error sending Slack notification: {e}")
    
    def _create_email_subject(self, impact_analysis: Dict, document_name: str) -> str:
        """Create email subject line."""
        impact_level = impact_analysis.get('impact_level', 'medium').upper()
        emoji = {
            'CRITICAL': '🔴',
            'HIGH': '🟠',
            'MEDIUM': '🟡',
            'LOW': '🟢'
        }.get(impact_level, '⚪')
        
        return f"{emoji} [{impact_level}] Policy Change: {document_name}"
    
    def _create_email_body(self, stakeholder: Dict, impact_analysis: Dict,
                          document_name: str, change_summary: Optional[str]) -> str:
        """Create HTML email body."""
        impact_level = impact_analysis.get('impact_level', 'medium')
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .header {{ background-color: #f4f4f4; padding: 20px; border-left: 4px solid #007bff; }}
                .content {{ padding: 20px; }}
                .impact-{impact_level} {{ 
                    background-color: {'#ffebee' if impact_level == 'critical' else '#fff3e0' if impact_level == 'high' else '#fffde7'};
                    padding: 15px;
                    border-radius: 5px;
                    margin: 15px 0;
                }}
                .section {{ margin: 20px 0; }}
                .label {{ font-weight: bold; color: #555; }}
                ul {{ margin: 10px 0; padding-left: 20px; }}
                .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; font-size: 0.9em; color: #666; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>Compliance Impact Alert</h2>
            </div>
            
            <div class="content">
                <p>Dear {stakeholder.get('name', 'Team Member')},</p>
                
                <p>A policy document has been modified, and our compliance analysis system has detected changes that may impact your area:</p>
                
                <div class="impact-{impact_level}">
                    <p><span class="label">Document:</span> {document_name}</p>
                    <p><span class="label">Impact Level:</span> <strong>{impact_level.upper()}</strong></p>
                </div>
        """
        
        if change_summary:
            html += f"""
                <div class="section">
                    <p class="label">Change Summary:</p>
                    <p>{change_summary.replace(chr(10), '<br>')}</p>
                </div>
            """
        
        html += f"""
                <div class="section">
                    <p class="label">Compliance Areas Affected:</p>
                    <ul>
        """
        
        for area in impact_analysis.get('compliance_areas', []):
            html += f"<li>{area}</li>"
        
        html += """
                    </ul>
                </div>
                
                <div class="section">
                    <p class="label">Risk Assessment:</p>
                    <p>{}</p>
                </div>
                
                <div class="section">
                    <p class="label">Recommended Actions:</p>
                    <ul>
        """.format(impact_analysis.get('risk_assessment', 'N/A'))
        
        for action in impact_analysis.get('recommended_actions', []):
            html += f"<li>{action}</li>"
        
        html += """
                    </ul>
                </div>
                
                <div class="section">
                    <p class="label">Affected Departments:</p>
                    <p>{}</p>
                </div>
                
                <p>Please review this change and take appropriate action as needed. For questions or concerns, contact the compliance team.</p>
                
                <div class="footer">
                    <p>This is an automated notification from the Compliance Impact Agent system.</p>
                    <p>To update your notification preferences, contact your system administrator.</p>
                </div>
            </div>
        </body>
        </html>
        """.format(", ".join(impact_analysis.get('affected_departments', ['Unknown'])))
        
        return html