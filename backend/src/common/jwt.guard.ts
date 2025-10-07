import { CanActivate, ExecutionContext, Injectable, UnauthorizedException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class JwtGuard implements CanActivate {
  constructor(private readonly jwt: JwtService, private readonly prisma: PrismaService) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const req = context.switchToHttp().getRequest();
    const header: string | undefined = req.headers['authorization'];
    if (!header || !header.startsWith('Bearer ')) throw new UnauthorizedException('Missing token');
    const token = header.slice(7);
    const payload = await this.jwt
      .verifyAsync(token)
      .catch(() => {
        throw new UnauthorizedException('Invalid token');
      });
    const session = await this.prisma.session.findUnique({ where: { jwtId: payload.jti } });
    if (!session) throw new UnauthorizedException('Session expired');
    req.user = { id: payload.sub };
    return true;
  }
}



