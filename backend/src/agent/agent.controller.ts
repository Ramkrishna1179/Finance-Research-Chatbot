import { Controller, Param, Post, Get, Req, Res, UseGuards } from '@nestjs/common';
import type { Response, Request } from 'express';
import { AgentService } from './agent.service';
import { JwtGuard } from '../common/jwt.guard';
import { MessagesService } from '../messages/messages.service';
import { SourcesService } from '../sources/sources.service';
import { PrismaService } from '../prisma/prisma.service';

@UseGuards(JwtGuard)
@Controller('agent')
export class AgentController {
  constructor(
    private readonly agent: AgentService,
    private readonly messages: MessagesService,
    private readonly sources: SourcesService,
    private readonly prisma: PrismaService,
  ) {}

  @Post('threads/:threadId/stream')
  async stream(@Param('threadId') threadId: string, @Req() req: Request, @Res() res: Response) {
    const { query } = (req.body as any) || {};
    const userId = (req as any).user.id;
    
    // Verify thread ownership
    const thread = await this.prisma.thread.findFirst({
      where: { id: threadId, userId }
    });
    
    if (!thread) {
      res.status(404).json({ error: 'Thread not found' });
      return;
    }

    // Store user message
    await this.messages.addUserMessage(threadId, String(query || ''));

    let assistantContent = '';
    let thinkingSteps: string[] = [];
    let sources: any[] = [];
    let tokens = 0;

    const upstream = await this.agent.streamChat(threadId, String(query || ''));
    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');

    let currentEventType = '';
    
    upstream.data.on('data', (chunk: Buffer) => {
      const text = chunk.toString();
      const lines = text.split('\n');
      
      for (const line of lines) {
        if (line.startsWith('event: ')) {
          currentEventType = line.slice(7).trim();
        } else if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6));
            
            if (currentEventType === 'thinking') {
              thinkingSteps.push(data.text);
            } else if (currentEventType === 'token') {
              assistantContent += data.text;
              tokens++;
            } else if (currentEventType === 'sources') {
              sources = data.items || [];
            }
          } catch (e) {
            // Ignore parsing errors
          }
        }
      }
      
      res.write(chunk);
    });

    upstream.data.on('end', async () => {
      // Store assistant message with trace data
      if (assistantContent.trim()) {
        await this.messages.addAssistantMessage(threadId, assistantContent, tokens, {
          thinking: thinkingSteps,
          sources: sources,
          timestamp: new Date().toISOString()
        });
      }

      // Store sources permanently for the thread
      if (sources.length > 0) {
        try {
          await this.sources.addSources(threadId, sources);
        } catch (error) {
          // Failed to store sources, continue without storing
        }
      }

      res.end();
    });

    upstream.data.on('error', async (error: any) => {
      // Store error message
      await this.messages.addAssistantMessage(threadId, `Error: ${error.message}`, 0, {
        error: true,
        timestamp: new Date().toISOString()
      });
      res.end();
    });
  }

  @Get('test')
  async test() {
    return { message: 'Test endpoint working' };
  }

  @Get('threads/:threadId/export/:format')
  async exportReport(
    @Param('threadId') threadId: string,
    @Param('format') format: 'markdown' | 'html',
    @Req() req: Request,
    @Res({ passthrough: false }) res: Response,
  ) {
    const userId = (req as any).user.id;
    
    // Verify thread ownership
    const thread = await this.prisma.thread.findFirst({
      where: { id: threadId, userId }
    });
    
    if (!thread) {
      res.status(404).json({ error: 'Thread not found' });
      return;
    }

    try {
      // Get thread messages and sources
      const messages = await this.messages.list(threadId);
      const sources = await this.sources.getSources(threadId);
      
      // Generate report content
      const reportContent = await this.agent.generateReport(threadId, userId, format, messages, sources);
      
      // Set proper headers for file download
      const timestamp = new Date().toISOString().split('T')[0];
      const filename = `finance-research-report-${timestamp}.${format}`;
      
      if (format === 'markdown') {
        res.setHeader('Content-Type', 'text/markdown; charset=utf-8');
        res.setHeader('Content-Disposition', `attachment; filename="${filename}"`);
      } else {
        res.setHeader('Content-Type', 'text/html; charset=utf-8');
        res.setHeader('Content-Disposition', `attachment; filename="${filename}"`);
      }
      
      res.send(reportContent);
    } catch (error) {
      res.status(500).json({ error: 'Failed to generate report' });
    }
  }
}


