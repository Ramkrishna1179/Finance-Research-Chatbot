import { Body, Controller, Get, Param, Post, Query, Req, UseGuards } from '@nestjs/common';
import { ThreadsService } from './threads.service';
import { JwtGuard } from '../common/jwt.guard';

@UseGuards(JwtGuard)
@Controller('threads')
export class ThreadsController {
  constructor(private readonly threads: ThreadsService) {}

  @Get()
  list(@Req() req: any, @Query('take') take?: string, @Query('skip') skip?: string) {
    return this.threads.list(req.user.id, take ? parseInt(take) : 20, skip ? parseInt(skip) : 0);
  }

  @Post()
  create(@Req() req: any, @Body() body: { title?: string }) {
    return this.threads.create(req.user.id, body.title);
  }

  @Get(':id')
  get(@Req() req: any, @Param('id') id: string) {
    return this.threads.get(req.user.id, id);
  }
}



