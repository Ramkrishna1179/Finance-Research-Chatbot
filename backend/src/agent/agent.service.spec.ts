import { Test, TestingModule } from '@nestjs/testing';
import { AgentService } from './agent.service';
import { PrismaService } from '../prisma/prisma.service';
import { MessagesService } from '../messages/messages.service';
import { SourcesService } from '../sources/sources.service';

jest.mock('axios');

describe('AgentService', () => {
  let service: AgentService;
  let prismaService: PrismaService;
  let messagesService: MessagesService;
  let sourcesService: SourcesService;

  const mockThread = {
    id: 'thread-1',
    userId: 'user-1',
    title: 'Test Thread',
    createdAt: new Date(),
    updatedAt: new Date(),
  };

  const mockMessage = {
    id: 'message-1',
    threadId: 'thread-1',
    role: 'user',
    content: 'Test query',
    tokens: 10,
    trace: null,
    createdAt: new Date(),
  };

  const mockSource = {
    id: 'source-1',
    threadId: 'thread-1',
    url: 'https://example.com/article',
    title: 'Test Article',
    snippet: 'Test snippet',
    relevanceScore: 0.85,
    createdAt: new Date(),
  };

  const mockPrismaService = {
    thread: {
      findUnique: jest.fn(),
    },
    source: {
      findMany: jest.fn(),
    },
  };

  const mockMessagesService = {
    addUserMessage: jest.fn(),
    addAssistantMessage: jest.fn(),
    list: jest.fn(),
  };

  const mockSourcesService = {
    create: jest.fn(),
    findAllByThread: jest.fn(),
    deduplicateSources: jest.fn(),
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [
        AgentService,
        {
          provide: PrismaService,
          useValue: mockPrismaService,
        },
        {
          provide: MessagesService,
          useValue: mockMessagesService,
        },
        {
          provide: SourcesService,
          useValue: mockSourcesService,
        },
      ],
    }).compile();

    service = module.get<AgentService>(AgentService);
    prismaService = module.get<PrismaService>(PrismaService);
    messagesService = module.get<MessagesService>(MessagesService);
    sourcesService = module.get<SourcesService>(SourcesService);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  describe('processQuery', () => {
    it('should process a query and return streaming response', async () => {
      const threadId = 'thread-1';
      const query = 'Test query';
      const userId = 'user-1';

      mockPrismaService.thread.findUnique.mockResolvedValue(mockThread);
      mockMessagesService.addUserMessage.mockResolvedValue(mockMessage);
      mockMessagesService.list.mockResolvedValue([mockMessage]);

      const result = await service.processQuery(threadId, query, userId);

      expect(mockPrismaService.thread.findUnique).toHaveBeenCalledWith({
        where: { id: threadId },
      });
      expect(mockMessagesService.addUserMessage).toHaveBeenCalledWith(threadId, query);
      expect(mockMessagesService.list).toHaveBeenCalledWith(threadId);
    });

    it('should throw error if thread not found', async () => {
      const threadId = 'thread-1';
      const query = 'Test query';
      const userId = 'user-1';

      mockPrismaService.thread.findUnique.mockResolvedValue(null);

      await expect(service.processQuery(threadId, query, userId)).rejects.toThrow('Thread not found');
    });

    it('should throw error if user does not own thread', async () => {
      const threadId = 'thread-1';
      const query = 'Test query';
      const userId = 'user-2'; // Different user

      mockPrismaService.thread.findUnique.mockResolvedValue(mockThread);

      await expect(service.processQuery(threadId, query, userId)).rejects.toThrow('Access denied');
    });
  });

  describe('generateReport', () => {
    it('should generate a markdown report for a thread', async () => {
      const threadId = 'thread-1';
      const userId = 'user-1';
      const format = 'markdown';
      const messages = [mockMessage];
      const sources = [mockSource];

      const axios = require('axios');
      axios.post.mockResolvedValue({
        data: '# Test Thread\n\nTest query\n\n## Sources\n\n- [Test Source](https://example.com/article)'
      });

      const result = await service.generateReport(threadId, userId, format, messages, sources);

      expect(axios.post).toHaveBeenCalledWith(
        expect.stringContaining('/chat/report'),
        expect.objectContaining({
          threadId,
          userId,
          format,
          messages,
          sources
        })
      );
      expect(result).toContain('# Test Thread');
      expect(result).toContain('Test query');
      expect(result).toContain('https://example.com/article');
    });

    it('should throw error if thread not found', async () => {
      const threadId = 'thread-1';
      const userId = 'user-1';
      const format = 'markdown';
      const messages = [];
      const sources = [];

      const axios = require('axios');
      axios.post.mockRejectedValue(new Error('Thread not found'));

      await expect(service.generateReport(threadId, userId, format, messages, sources)).rejects.toThrow('Thread not found');
    });
  });

  describe('exportReport', () => {
    it('should export report in different formats', async () => {
      const threadId = 'thread-1';
      const userId = 'user-1';
      const format = 'html';

      mockPrismaService.thread.findUnique.mockResolvedValue(mockThread);
      mockMessagesService.list.mockResolvedValue([mockMessage]);
      mockPrismaService.source.findMany.mockResolvedValue([mockSource]);

      const result = await service.exportReport(threadId, userId, format);

      expect(result).toContain('<html>');
      expect(result).toContain('Thread Report');
    });

    it('should export markdown format by default', async () => {
      const threadId = 'thread-1';
      const userId = 'user-1';

      mockPrismaService.thread.findUnique.mockResolvedValue(mockThread);
      mockMessagesService.list.mockResolvedValue([mockMessage]);
      mockPrismaService.source.findMany.mockResolvedValue([mockSource]);

      const result = await service.exportReport(threadId, userId);

      expect(result).toContain('# Thread Report');
      expect(result).toContain('## Sources');
    });
  });

  describe('getAgentHealth', () => {
    it('should return agent health status', async () => {
      const result = await service.getAgentHealth();

      expect(result).toHaveProperty('status');
      expect(result).toHaveProperty('timestamp');
    });
  });

  describe('validateThreadAccess', () => {
    it('should validate thread access for user', async () => {
      const threadId = 'thread-1';
      const userId = 'user-1';

      mockPrismaService.thread.findUnique.mockResolvedValue(mockThread);

      const result = await service.validateThreadAccess(threadId, userId);

      expect(result).toEqual(mockThread);
    });

    it('should throw error if thread not found', async () => {
      const threadId = 'thread-1';
      const userId = 'user-1';

      mockPrismaService.thread.findUnique.mockResolvedValue(null);

      await expect(service.validateThreadAccess(threadId, userId)).rejects.toThrow('Thread not found');
    });

    it('should throw error if access denied', async () => {
      const threadId = 'thread-1';
      const userId = 'user-2';

      mockPrismaService.thread.findUnique.mockResolvedValue(mockThread);

      await expect(service.validateThreadAccess(threadId, userId)).rejects.toThrow('Access denied');
    });
  });
});
