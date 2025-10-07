import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class ThreadsService {
  constructor(private readonly prisma: PrismaService) {}

  list(userId: string, take = 20, skip = 0) {
    return this.prisma.thread.findMany({ where: { userId }, take, skip, orderBy: { updatedAt: 'desc' } });
  }

  create(userId: string, title?: string) {
    return this.prisma.thread.create({ data: { userId, title } });
  }

  get(userId: string, id: string) {
    return this.prisma.thread.findFirst({ where: { id, userId }, include: { messages: true, sources: true } });
  }
}



