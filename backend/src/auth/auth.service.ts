import { randomUUID } from 'crypto';
import { Injectable, UnauthorizedException } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';
import * as bcrypt from 'bcrypt';
import { JwtService } from '@nestjs/jwt';

@Injectable()
export class AuthService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly jwt: JwtService,
  ) {}

  async register(userData: { email: string; password: string }) {
    const { email, password } = userData;
    const existing = await this.prisma.user.findUnique({ where: { email } });
    if (existing) throw new UnauthorizedException('User already exists');
    const passwordHash = await bcrypt.hash(password, 10);
    const user = await this.prisma.user.create({ data: { email, passwordHash } });
    const token = await this.issueJwt(user.id);
    return { user: { id: user.id, email: user.email }, token };
  }

  async login(loginData: { email: string; password: string }) {
    const { email, password } = loginData;
    const user = await this.prisma.user.findUnique({ where: { email } });
    if (!user) throw new UnauthorizedException('Invalid credentials');
    const ok = await bcrypt.compare(password, user.passwordHash);
    if (!ok) throw new UnauthorizedException('Invalid credentials');
    const token = await this.issueJwt(user.id);
    return { user: { id: user.id, email: user.email }, token };
  }

  async validateUser(userId: string) {
    return this.prisma.user.findUnique({ where: { id: userId } });
  }

  private async issueJwt(userId: string) {
    const jwtId = randomUUID();
    const token = await this.jwt.signAsync({ sub: userId, jti: jwtId });
    const expiresAt = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000);
    await this.prisma.session.create({ data: { userId, jwtId, expiresAt } });
    return token;
  }
}



