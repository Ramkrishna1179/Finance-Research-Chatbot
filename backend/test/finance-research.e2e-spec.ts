import { Test, TestingModule } from '@nestjs/testing';
import { INestApplication } from '@nestjs/common';
import * as request from 'supertest';
import { AppModule } from '../src/app.module';
import { PrismaService } from '../src/prisma/prisma.service';

describe('Finance Research E2E (e2e)', () => {
  let app: INestApplication;
  let prismaService: PrismaService;
  let authToken: string;
  let userId: string;
  let threadId: string;

  beforeAll(async () => {
    const moduleFixture: TestingModule = await Test.createTestingModule({
      imports: [AppModule],
    }).compile();

    app = moduleFixture.createNestApplication();
    prismaService = moduleFixture.get<PrismaService>(PrismaService);
    await app.init();
  });

  afterAll(async () => {
    // Clean up test data
    if (threadId) {
      await prismaService.message.deleteMany({ where: { threadId } });
      await prismaService.thread.delete({ where: { id: threadId } });
    }
    if (userId) {
      await prismaService.session.deleteMany({ where: { userId } });
      await prismaService.user.delete({ where: { id: userId } });
    }
    await app.close();
  });

  describe('Authentication Flow', () => {
    it('should register a new user', async () => {
      const registerData = {
        email: 'test@example.com',
        password: 'password123',
      };

      const response = await request(app.getHttpServer())
        .post('/auth/register')
        .send(registerData)
        .expect(201);

      expect(response.body).toHaveProperty('token');
      expect(response.body).toHaveProperty('user');
      expect(response.body.user.email).toBe(registerData.email);

      authToken = response.body.token;
      userId = response.body.user.id;
    });

    it('should login existing user', async () => {
      const loginData = {
        email: 'test@example.com',
        password: 'password123',
      };

      const response = await request(app.getHttpServer())
        .post('/auth/login')
        .send(loginData)
        .expect(200);

      expect(response.body).toHaveProperty('token');
      expect(response.body).toHaveProperty('user');
      expect(response.body.user.email).toBe(loginData.email);
    });

    it('should reject invalid credentials', async () => {
      const loginData = {
        email: 'test@example.com',
        password: 'wrongpassword',
      };

      await request(app.getHttpServer())
        .post('/auth/login')
        .send(loginData)
        .expect(401);
    });
  });

  describe('Thread Management', () => {
    it('should create a new thread', async () => {
      const threadData = {
        title: 'HDFC Bank Analysis',
      };

      const response = await request(app.getHttpServer())
        .post('/threads')
        .set('Authorization', `Bearer ${authToken}`)
        .send(threadData)
        .expect(201);

      expect(response.body).toHaveProperty('id');
      expect(response.body.title).toBe(threadData.title);
      expect(response.body.userId).toBe(userId);

      threadId = response.body.id;
    });

    it('should list user threads', async () => {
      const response = await request(app.getHttpServer())
        .get('/threads')
        .set('Authorization', `Bearer ${authToken}`)
        .expect(200);

      expect(Array.isArray(response.body)).toBe(true);
      expect(response.body.length).toBeGreaterThan(0);
      expect(response.body[0]).toHaveProperty('id');
      expect(response.body[0]).toHaveProperty('title');
    });

    it('should get thread details', async () => {
      const response = await request(app.getHttpServer())
        .get(`/threads/${threadId}`)
        .set('Authorization', `Bearer ${authToken}`)
        .expect(200);

      expect(response.body).toHaveProperty('id', threadId);
      expect(response.body).toHaveProperty('title');
      expect(response.body).toHaveProperty('messages');
    });
  });

  describe('Message Management', () => {
    it('should add a user message', async () => {
      const messageData = {
        content: 'Is HDFC Bank undervalued vs peers in last 2 quarters?',
      };

      const response = await request(app.getHttpServer())
        .post(`/messages/${threadId}/user`)
        .set('Authorization', `Bearer ${authToken}`)
        .send(messageData)
        .expect(201);

      expect(response.body).toHaveProperty('id');
      expect(response.body.content).toBe(messageData.content);
      expect(response.body.role).toBe('user');
      expect(response.body.threadId).toBe(threadId);
    });

    it('should list messages for a thread', async () => {
      const response = await request(app.getHttpServer())
        .get(`/messages/${threadId}`)
        .set('Authorization', `Bearer ${authToken}`)
        .expect(200);

      expect(Array.isArray(response.body)).toBe(true);
      expect(response.body.length).toBeGreaterThan(0);
      expect(response.body[0]).toHaveProperty('id');
      expect(response.body[0]).toHaveProperty('content');
      expect(response.body[0]).toHaveProperty('role');
    });
  });

  describe('Agent Integration', () => {
    it('should stream chat response', async () => {
      const chatData = {
        query: 'Is HDFC Bank undervalued vs peers in last 2 quarters?',
      };

      const response = await request(app.getHttpServer())
        .post(`/agent/threads/${threadId}/stream`)
        .set('Authorization', `Bearer ${authToken}`)
        .send(chatData)
        .expect(200);

      // Check that response is streaming
      expect(response.headers['content-type']).toContain('text/event-stream');
    });

    it('should check agent health', async () => {
      const response = await request(app.getHttpServer())
        .get('/agent/health')
        .expect(200);

      expect(response.body).toHaveProperty('status', 'healthy');
    });
  });

  describe('Authorization', () => {
    it('should reject requests without token', async () => {
      await request(app.getHttpServer())
        .get('/threads')
        .expect(401);
    });

    it('should reject requests with invalid token', async () => {
      await request(app.getHttpServer())
        .get('/threads')
        .set('Authorization', 'Bearer invalid-token')
        .expect(401);
    });
  });

  describe('Error Handling', () => {
    it('should handle non-existent thread', async () => {
      await request(app.getHttpServer())
        .get('/threads/non-existent-id')
        .set('Authorization', `Bearer ${authToken}`)
        .expect(404);
    });

    it('should handle invalid thread ID format', async () => {
      await request(app.getHttpServer())
        .get('/threads/invalid-id')
        .set('Authorization', `Bearer ${authToken}`)
        .expect(400);
    });
  });
});
