import axios from 'axios';

export class AgentService {
  private readonly baseUrl: string;
  constructor() {
    this.baseUrl = process.env.AGENT_URL || 'http://localhost:8000';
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
}
