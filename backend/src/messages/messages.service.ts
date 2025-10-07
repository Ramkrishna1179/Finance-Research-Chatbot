import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class MessagesService {
  constructor(private readonly prisma: PrismaService) {}

  async findOne(id: string) {
    return this.prisma.message.findUnique({ where: { id } });
  }

  async update(id: string, updateData: { content?: string; tokens?: number; trace?: any }) {
    return this.prisma.message.update({
      where: { id },
      data: updateData
    });
  }

  async remove(id: string) {
    return this.prisma.message.delete({ where: { id } });
  }

  async addUserMessage(threadId: string, content: string) {
    return this.prisma.message.create({ data: { threadId, role: 'user', content } as any });
  }

  async addAssistantMessage(threadId: string, content: string, tokens?: number, trace?: any) {
    return this.prisma.message.create({ data: { threadId, role: 'assistant', content, tokens, trace } as any });
  }

  list(threadId: string, take = 100, skip = 0) {
    return this.prisma.message.findMany({ where: { threadId }, take, skip, orderBy: { createdAt: 'asc' } });
  }
}


