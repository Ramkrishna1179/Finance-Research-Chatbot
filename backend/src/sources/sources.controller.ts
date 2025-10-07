import { Controller, Get, Post, Delete, Param, Body, UseGuards } from '@nestjs/common';
import { SourcesService } from './sources.service';
import { JwtGuard } from '../common/jwt.guard';
import { PrismaService } from '../prisma/prisma.service';

@UseGuards(JwtGuard)
@Controller('sources')
export class SourcesController {
  constructor(
    private readonly sourcesService: SourcesService,
    private readonly prisma: PrismaService
  ) {}

  @Get('thread/:threadId')
  async getSources(@Param('threadId') threadId: string) {
    return this.sourcesService.getSources(threadId);
  }

  @Post('thread/:threadId')
  async addSources(
    @Param('threadId') threadId: string,
    @Body() body: { sources: Array<{ url: string; title: string; snippet?: string }> }
  ) {
    return this.sourcesService.addSources(threadId, body.sources);
  }

  @Delete(':sourceId')
  async deleteSource(@Param('sourceId') sourceId: string) {
    return this.sourcesService.deleteSource(sourceId);
  }

  @Delete('thread/:threadId')
  async deleteSourcesForThread(@Param('threadId') threadId: string) {
    return this.sourcesService.deleteSourcesForThread(threadId);
  }
}
