import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class SourcesService {
  constructor(private readonly prisma: PrismaService) {}

  async addSources(threadId: string, sources: Array<{ url: string; title: string; snippet?: string }>) {
    // Remove existing sources for this thread to avoid duplicates
    await this.prisma.source.deleteMany({
      where: { threadId }
    });

    // Add new sources
    const sourceData = sources.map(source => ({
      threadId,
      url: source.url,
      title: source.title,
      snippet: source.snippet || null
    }));

    return this.prisma.source.createMany({
      data: sourceData
    });
  }

  async getSources(threadId: string) {
    return this.prisma.source.findMany({
      where: { threadId },
      orderBy: { createdAt: 'desc' }
    });
  }

  async deleteSource(sourceId: string) {
    return this.prisma.source.delete({
      where: { id: sourceId }
    });
  }

  async deleteSourcesForThread(threadId: string) {
    return this.prisma.source.deleteMany({
      where: { threadId }
    });
  }
}
