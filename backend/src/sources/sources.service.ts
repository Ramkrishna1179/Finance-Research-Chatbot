import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class SourcesService {
  constructor(private readonly prisma: PrismaService) {}

  async create(createSourceDto: { threadId: string; url: string; title: string; snippet?: string }) {
    return this.prisma.source.create({
      data: createSourceDto
    });
  }

  async findAllByThread(threadId: string) {
    return this.prisma.source.findMany({
      where: { threadId },
      orderBy: { createdAt: 'desc' }
    });
  }

  async findOne(id: string) {
    return this.prisma.source.findUnique({ where: { id } });
  }

  async update(id: string, updateSourceDto: { url?: string; title?: string; snippet?: string }) {
    return this.prisma.source.update({
      where: { id },
      data: updateSourceDto
    });
  }

  async remove(id: string) {
    return this.prisma.source.delete({ where: { id } });
  }

  async removeAllByThread(threadId: string) {
    return this.prisma.source.deleteMany({
      where: { threadId }
    });
  }

  async deduplicateSources(threadId: string) {
    const sources = await this.prisma.source.findMany({
      where: { threadId }
    });

    const urlMap = new Map();
    const duplicates: any[] = [];

    sources.forEach(source => {
      if (urlMap.has(source.url)) {
        duplicates.push(source);
      } else {
        urlMap.set(source.url, source);
      }
    });

    for (const duplicate of duplicates) {
      await this.prisma.source.delete({
        where: { id: duplicate.id }
      });
    }

    return { removed: duplicates.length };
  }

  async addSources(threadId: string, sources: Array<{ url: string; title: string; snippet?: string }>) {
    await this.prisma.source.deleteMany({
      where: { threadId }
    });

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
    return this.findAllByThread(threadId);
  }

  async deleteSource(sourceId: string) {
    return this.remove(sourceId);
  }

  async deleteSourcesForThread(threadId: string) {
    return this.removeAllByThread(threadId);
  }
}
