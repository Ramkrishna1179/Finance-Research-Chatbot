import { Module } from '@nestjs/common';
import { AuthModule } from '../auth/auth.module';
import { AgentController } from './agent.controller';
import { AgentService } from './agent.service';
import { MessagesModule } from '../messages/messages.module';
import { SourcesModule } from '../sources/sources.module';
import { PrismaModule } from '../prisma/prisma.module';

@Module({
  imports: [AuthModule, MessagesModule, SourcesModule, PrismaModule],
  controllers: [AgentController],
  providers: [AgentService],
})
export class AgentModule {}


