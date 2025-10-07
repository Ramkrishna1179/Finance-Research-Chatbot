import { Test, TestingModule } from '@nestjs/testing';
import { ThreadsService } from './threads.service';
import { PrismaService } from '../prisma/prisma.service';

describe('ThreadsService', () => {
  let service: ThreadsService;
  let prismaService: PrismaService;

  const mockThread = {
    id: 'thread-1',
    userId: 'user-1',
    title: 'Test Thread',
    createdAt: new Date(),
    updatedAt: new Date(),
  };

  const mockPrismaService = {
    thread: {
      findMany: jest.fn(),
      findUnique: jest.fn(),
      create: jest.fn(),
      update: jest.fn(),
      delete: jest.fn(),
    },
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [
        ThreadsService,
        {
          provide: PrismaService,
          useValue: mockPrismaService,
        },
      ],
    }).compile();

    service = module.get<ThreadsService>(ThreadsService);
    prismaService = module.get<PrismaService>(PrismaService);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  describe('findAll', () => {
    it('should return all threads for a user', async () => {
      const userId = 'user-1';
      const threads = [mockThread];

      mockPrismaService.thread.findMany.mockResolvedValue(threads);

      const result = await service.findAll(userId, 10, 0);

      expect(mockPrismaService.thread.findMany).toHaveBeenCalledWith({
        where: { userId },
        take: 10,
        skip: 0,
        orderBy: { createdAt: 'desc' },
      });
      expect(result).toEqual(threads);
    });
  });

  describe('findOne', () => {
    it('should return a thread by id', async () => {
      const threadId = 'thread-1';

      mockPrismaService.thread.findUnique.mockResolvedValue(mockThread);

      const result = await service.findOne(threadId);

      expect(mockPrismaService.thread.findUnique).toHaveBeenCalledWith({
        where: { id: threadId },
        include: {
          messages: {
            orderBy: { createdAt: 'asc' },
            take: 100,
          },
        },
      });
      expect(result).toEqual(mockThread);
    });

    it('should return null if thread not found', async () => {
      const threadId = 'thread-1';

      mockPrismaService.thread.findUnique.mockResolvedValue(null);

      const result = await service.findOne(threadId);

      expect(result).toBeNull();
    });
  });

  describe('create', () => {
    it('should create a new thread', async () => {
      const createThreadDto = {
        title: 'New Thread',
      };
      const userId = 'user-1';

      mockPrismaService.thread.create.mockResolvedValue(mockThread);

      const result = await service.create(createThreadDto, userId);

      expect(mockPrismaService.thread.create).toHaveBeenCalledWith({
        data: {
          ...createThreadDto,
          userId,
        },
      });
      expect(result).toEqual(mockThread);
    });
  });

  describe('update', () => {
    it('should update a thread', async () => {
      const threadId = 'thread-1';
      const updateThreadDto = {
        title: 'Updated Thread',
      };

      mockPrismaService.thread.update.mockResolvedValue({
        ...mockThread,
        ...updateThreadDto,
      });

      const result = await service.update(threadId, updateThreadDto);

      expect(mockPrismaService.thread.update).toHaveBeenCalledWith({
        where: { id: threadId },
        data: updateThreadDto,
      });
      expect(result.title).toBe('Updated Thread');
    });
  });

  describe('remove', () => {
    it('should delete a thread', async () => {
      const threadId = 'thread-1';

      mockPrismaService.thread.delete.mockResolvedValue(mockThread);

      const result = await service.remove(threadId);

      expect(mockPrismaService.thread.delete).toHaveBeenCalledWith({
        where: { id: threadId },
      });
      expect(result).toEqual(mockThread);
    });
  });
});
