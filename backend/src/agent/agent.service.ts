import { Injectable } from '@nestjs/common';
import axios from 'axios';
import { PrismaService } from '../prisma/prisma.service';
import { MessagesService } from '../messages/messages.service';

@Injectable()
export class AgentService {
  private readonly baseUrl: string;
  
  constructor(
    private readonly prisma: PrismaService,
    private readonly messagesService: MessagesService,
  ) {
    this.baseUrl = process.env.AGENT_URL || 'http://localhost:8000';
  }

  async processQuery(threadId: string, query: string, userId: string) {
    const thread = await this.validateThreadAccess(threadId, userId);
    await this.messagesService.addUserMessage(threadId, query);
    const messages = await this.messagesService.list(threadId);
    return { thread, messages };
  }

  async validateThreadAccess(threadId: string, userId: string) {
    const thread = await this.prisma.thread.findUnique({
      where: { id: threadId }
    });

    if (!thread) {
      throw new Error('Thread not found');
    }

    if (thread.userId !== userId) {
      throw new Error('Access denied');
    }

    return thread;
  }

  async streamChat(threadId: string, query: string) {
    const url = `${this.baseUrl}/chat/stream`;
    return axios.post(url, { threadId, query }, { responseType: 'stream' });
  }

  async generateReport(threadId: string, userId: string, format: 'markdown' | 'html', messages: any[], sources: any[]) {
    const url = `${this.baseUrl}/chat/report`;
    const response = await axios.post(url, {
      threadId,
      userId,
      format,
      messages,
      sources
    });
    return response.data;
  }

  async exportReport(threadId: string, userId: string, format: 'markdown' | 'html' = 'markdown') {
    await this.validateThreadAccess(threadId, userId);
    
    const messages = await this.messagesService.list(threadId);
    const sources = await this.prisma.source.findMany({
      where: { threadId }
    });

    if (format === 'html') {
      return this.generateHtmlReport(threadId, messages, sources);
    } else {
      return this.generateMarkdownReport(threadId, messages, sources);
    }
  }

  async getAgentHealth() {
    try {
      const response = await axios.get(`${this.baseUrl}/health`);
      return {
        status: 'healthy',
        timestamp: new Date().toISOString(),
        agentStatus: response.data
      };
    } catch (error) {
      return {
        status: 'unhealthy',
        timestamp: new Date().toISOString(),
        error: error.message
      };
    }
  }

  private generateMarkdownReport(threadId: string, messages: any[], sources: any[]): string {
    let report = `# Thread Report\n\n`;
    report += `**Thread ID:** ${threadId}\n\n`;
    
    report += `## Messages\n\n`;
    messages.forEach(msg => {
      report += `### ${msg.role}\n${msg.content}\n\n`;
    });

    if (sources.length > 0) {
      report += `## Sources\n\n`;
      sources.forEach(source => {
        report += `- [${source.title}](${source.url})\n`;
      });
    }

    return report;
  }

  private generateHtmlReport(threadId: string, messages: any[], sources: any[]): string {
    let html = `<html><head><title>Thread Report</title></head><body>`;
    html += `<h1>Thread Report</h1>`;
    html += `<p><strong>Thread ID:</strong> ${threadId}</p>`;
    
    html += `<h2>Messages</h2>`;
    messages.forEach(msg => {
      html += `<h3>${msg.role}</h3><p>${msg.content}</p>`;
    });

    if (sources.length > 0) {
      html += `<h2>Sources</h2><ul>`;
      sources.forEach(source => {
        html += `<li><a href="${source.url}">${source.title}</a></li>`;
      });
      html += `</ul>`;
    }

    html += `</body></html>`;
    return html;
  }
}
