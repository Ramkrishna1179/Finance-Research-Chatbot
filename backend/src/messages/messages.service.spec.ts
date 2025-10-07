import { Test, TestingModule } from '@nestjs/testing';
import { MessagesService } from './messages.service';
import { PrismaService } from '../prisma/prisma.service';

describe('MessagesService', () => {
  let service: MessagesService;
  let prismaService: PrismaService;

  const mockMessage = {
    id: 'message-1',
    threadId: 'thread-1',
    role: 'user',
    content: 'Test message',
    tokens: 10,
    trace: null,
    createdAt: new Date(),
  };

  const mockPrismaService = {
    message: {
      create: jest.fn(),
      findMany: jest.fn(),
      findUnique: jest.fn(),
      update: jest.fn(),
      delete: jest.fn(),
    },
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [
        MessagesService,
        {
          provide: PrismaService,
          useValue: mockPrismaService,
        },
      ],
    }).compile();

    service = module.get<MessagesService>(MessagesService);
    prismaService = module.get<PrismaService>(PrismaService);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  describe('addUserMessage', () => {
    it('should add a user message', async () => {
      const threadId = 'thread-1';
      const content = 'Test message';

      mockPrismaService.message.create.mockResolvedValue(mockMessage);

      const result = await service.addUserMessage(threadId, content);

      expect(mockPrismaService.message.create).toHaveBeenCalledWith({
        data: {
          threadId,
          role: 'user',
          content,
        },
      });
      expect(result).toEqual(mockMessage);
    });
  });

  describe('addAssistantMessage', () => {
    it('should add an assistant message', async () => {
      const threadId = 'thread-1';
      const content = 'Assistant response';
      const tokens = 20;
      const trace = { step: 'analysis' };

      const expectedMessage = {
        ...mockMessage,
        role: 'assistant',
        content,
        tokens,
        trace,
      };

      mockPrismaService.message.create.mockResolvedValue(expectedMessage);

      const result = await service.addAssistantMessage(threadId, content, tokens, trace);

      expect(mockPrismaService.message.create).toHaveBeenCalledWith({
        data: {
          threadId,
          role: 'assistant',
          content,
          tokens,
          trace,
        },
      });
      expect(result).toEqual(expectedMessage);
    });
  });

  describe('list', () => {
    it('should list messages for a thread', async () => {
      const threadId = 'thread-1';
      const messages = [mockMessage];

      mockPrismaService.message.findMany.mockResolvedValue(messages);

      const result = await service.list(threadId, 100, 0);

      expect(mockPrismaService.message.findMany).toHaveBeenCalledWith({
        where: { threadId },
        take: 100,
        skip: 0,
        orderBy: { createdAt: 'asc' },
      });
      expect(result).toEqual(messages);
    });

    it('should use default pagination parameters', async () => {
      const threadId = 'thread-1';
      const messages = [mockMessage];

      mockPrismaService.message.findMany.mockResolvedValue(messages);

      await service.list(threadId);

      expect(mockPrismaService.message.findMany).toHaveBeenCalledWith({
        where: { threadId },
        take: 100,
        skip: 0,
        orderBy: { createdAt: 'asc' },
      });
    });
  });

  describe('findOne', () => {
    it('should find a message by id', async () => {
      const messageId = 'message-1';

      mockPrismaService.message.findUnique.mockResolvedValue(mockMessage);

      const result = await service.findOne(messageId);

      expect(mockPrismaService.message.findUnique).toHaveBeenCalledWith({
        where: { id: messageId },
      });
      expect(result).toEqual(mockMessage);
    });

    it('should return null if message not found', async () => {
      const messageId = 'message-1';

      mockPrismaService.message.findUnique.mockResolvedValue(null);

      const result = await service.findOne(messageId);

      expect(result).toBeNull();
    });
  });

  describe('update', () => {
    it('should update a message', async () => {
      const messageId = 'message-1';
      const updateData = {
        content: 'Updated message',
        tokens: 15,
      };

      const updatedMessage = {
        ...mockMessage,
        ...updateData,
      };

      mockPrismaService.message.update.mockResolvedValue(updatedMessage);

      const result = await service.update(messageId, updateData);

      expect(mockPrismaService.message.update).toHaveBeenCalledWith({
        where: { id: messageId },
        data: updateData,
      });
      expect(result).toEqual(updatedMessage);
    });
  });

  describe('remove', () => {
    it('should delete a message', async () => {
      const messageId = 'message-1';

      mockPrismaService.message.delete.mockResolvedValue(mockMessage);

      const result = await service.remove(messageId);

      expect(mockPrismaService.message.delete).toHaveBeenCalledWith({
        where: { id: messageId },
      });
      expect(result).toEqual(mockMessage);
    });
  });
});
