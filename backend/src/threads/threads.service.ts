import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class ThreadsService {
  constructor(private readonly prisma: PrismaService) {}

  async findAll(userId: string, take = 20, skip = 0) {
    return this.prisma.thread.findMany({ 
      where: { userId }, 
      take, 
      skip, 
      orderBy: { updatedAt: 'desc' } 
    });
  }

  async findOne(id: string) {
    return this.prisma.thread.findUnique({ where: { id } });
  }

  async create(createThreadDto: { title?: string }, userId: string) {
    return this.prisma.thread.create({ 
      data: { 
        ...createThreadDto,
        title: createThreadDto.title || 'New Thread',
        userId 
      } 
    });
  }

  async update(id: string, updateThreadDto: { title?: string }) {
    return this.prisma.thread.update({
      where: { id },
      data: updateThreadDto
    });
  }

  async remove(id: string) {
    return this.prisma.thread.delete({ where: { id } });
  }

  list(userId: string, take = 20, skip = 0) {
    return this.findAll(userId, take, skip);
  }

  get(userId: string, id: string) {
    return this.prisma.thread.findFirst({ where: { id, userId }, include: { messages: true, sources: true } });
  }
}



