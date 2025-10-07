import { Body, Controller, Get, Param, Post, Query, Req, UseGuards } from '@nestjs/common';
import { MessagesService } from './messages.service';
import { JwtGuard } from '../common/jwt.guard';
import { PrismaService } from '../prisma/prisma.service';

@UseGuards(JwtGuard)
@Controller('messages')
export class MessagesController {
  constructor(private readonly messages: MessagesService, private readonly prisma: PrismaService) {}

  @Get(':threadId')
  async list(@Req() req: any, @Param('threadId') threadId: string, @Query('take') take?: string, @Query('skip') skip?: string) {
    const thread = await this.prisma.thread.findFirst({ where: { id: threadId, userId: req.user.id } });
    if (!thread) return [];
    return this.messages.list(threadId, take ? parseInt(take) : 100, skip ? parseInt(skip) : 0);
  }

  @Post(':threadId/user')
  async addUser(@Req() req: any, @Param('threadId') threadId: string, @Body() body: { content: string }) {
    const thread = await this.prisma.thread.findFirst({ where: { id: threadId, userId: req.user.id } });
    if (!thread) return { ok: false };
    return this.messages.addUserMessage(threadId, body.content);
  }
}


