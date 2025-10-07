import { Test, TestingModule } from '@nestjs/testing';
import { SourcesService } from './sources.service';
import { PrismaService } from '../prisma/prisma.service';

describe('SourcesService', () => {
  let service: SourcesService;
  let prismaService: PrismaService;

  const mockSource = {
    id: 'source-1',
    threadId: 'thread-1',
    url: 'https://example.com/article',
    title: 'Test Article',
    snippet: 'Test snippet content',
    relevanceScore: 0.85,
    createdAt: new Date(),
  };

  const mockPrismaService = {
    source: {
      create: jest.fn(),
      findMany: jest.fn(),
      findUnique: jest.fn(),
      update: jest.fn(),
      delete: jest.fn(),
      deleteMany: jest.fn(),
    },
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [
        SourcesService,
        {
          provide: PrismaService,
          useValue: mockPrismaService,
        },
      ],
    }).compile();

    service = module.get<SourcesService>(SourcesService);
    prismaService = module.get<PrismaService>(PrismaService);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  describe('create', () => {
    it('should create a new source', async () => {
      const createSourceDto = {
        threadId: 'thread-1',
        url: 'https://example.com/article',
        title: 'Test Article',
        snippet: 'Test snippet content',
        relevanceScore: 0.85,
      };

      mockPrismaService.source.create.mockResolvedValue(mockSource);

      const result = await service.create(createSourceDto);

      expect(mockPrismaService.source.create).toHaveBeenCalledWith({
        data: createSourceDto,
      });
      expect(result).toEqual(mockSource);
    });
  });

  describe('findAllByThread', () => {
    it('should find all sources for a thread', async () => {
      const threadId = 'thread-1';
      const sources = [mockSource];

      mockPrismaService.source.findMany.mockResolvedValue(sources);

      const result = await service.findAllByThread(threadId);

      expect(mockPrismaService.source.findMany).toHaveBeenCalledWith({
        where: { threadId },
        orderBy: { relevanceScore: 'desc' },
      });
      expect(result).toEqual(sources);
    });
  });

  describe('findOne', () => {
    it('should find a source by id', async () => {
      const sourceId = 'source-1';

      mockPrismaService.source.findUnique.mockResolvedValue(mockSource);

      const result = await service.findOne(sourceId);

      expect(mockPrismaService.source.findUnique).toHaveBeenCalledWith({
        where: { id: sourceId },
      });
      expect(result).toEqual(mockSource);
    });

    it('should return null if source not found', async () => {
      const sourceId = 'source-1';

      mockPrismaService.source.findUnique.mockResolvedValue(null);

      const result = await service.findOne(sourceId);

      expect(result).toBeNull();
    });
  });

  describe('update', () => {
    it('should update a source', async () => {
      const sourceId = 'source-1';
      const updateSourceDto = {
        title: 'Updated Title',
        relevanceScore: 0.95,
      };

      const updatedSource = {
        ...mockSource,
        ...updateSourceDto,
      };

      mockPrismaService.source.update.mockResolvedValue(updatedSource);

      const result = await service.update(sourceId, updateSourceDto);

      expect(mockPrismaService.source.update).toHaveBeenCalledWith({
        where: { id: sourceId },
        data: updateSourceDto,
      });
      expect(result).toEqual(updatedSource);
    });
  });

  describe('remove', () => {
    it('should delete a source', async () => {
      const sourceId = 'source-1';

      mockPrismaService.source.delete.mockResolvedValue(mockSource);

      const result = await service.remove(sourceId);

      expect(mockPrismaService.source.delete).toHaveBeenCalledWith({
        where: { id: sourceId },
      });
      expect(result).toEqual(mockSource);
    });
  });

  describe('removeAllByThread', () => {
    it('should delete all sources for a thread', async () => {
      const threadId = 'thread-1';

      mockPrismaService.source.deleteMany.mockResolvedValue({ count: 3 });

      const result = await service.removeAllByThread(threadId);

      expect(mockPrismaService.source.deleteMany).toHaveBeenCalledWith({
        where: { threadId },
      });
      expect(result).toEqual({ count: 3 });
    });
  });

  describe('deduplicateSources', () => {
    it('should deduplicate sources by URL', async () => {
      const threadId = 'thread-1';
      const sources = [
        { ...mockSource, url: 'https://example.com/article1' },
        { ...mockSource, id: 'source-2', url: 'https://example.com/article2' },
        { ...mockSource, id: 'source-3', url: 'https://example.com/article1' }, // Duplicate
      ];

      mockPrismaService.source.findMany.mockResolvedValue(sources);
      mockPrismaService.source.delete.mockResolvedValue(mockSource);

      await service.deduplicateSources(threadId);

      expect(mockPrismaService.source.findMany).toHaveBeenCalledWith({
        where: { threadId },
      });
      expect(mockPrismaService.source.delete).toHaveBeenCalledWith({
        where: { id: 'source-3' },
      });
    });
  });
});
