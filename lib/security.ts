import crypto from 'node:crypto';
import type { SqlClient } from './db.ts';

export const RATE_LIMIT_MAX_REQUESTS = 5;
export const RATE_LIMIT_WINDOW_MINUTES = 15;

export function getClientIp(request: Request): string {
  const vercelIp = request.headers.get('x-vercel-forwarded-for');
  if (vercelIp) return vercelIp.split(',')[0]?.trim() || 'unknown';

  const forwarded = request.headers.get('x-forwarded-for');
  if (forwarded) return forwarded.split(',')[0]?.trim() || 'unknown';

  const realIp = request.headers.get('x-real-ip');
  if (realIp) return realIp.trim();

  return 'unknown';
}

/**
 * Privacy-preserving IP hash using server-only secret salt.
 */
export function hashIp(ip: string): string {
  const salt =
    process.env.IP_HASH_SALT ||
    process.env.ADMIN_API_KEY ||
    'ajp-school-sohna-fallback-salt';
  return crypto.createHmac('sha256', salt).update(ip).digest('hex');
}

export interface RateLimitResult {
  allowed: boolean;
  remaining: number;
  retryAfterSeconds: number;
}

/**
 * Distributed, serverless-safe rate limiter backed by Neon Postgres.
 * Unlike in-memory Maps, this works accurately across all concurrent Vercel Function instances.
 */
export async function checkRateLimit(
  sql: SqlClient,
  ipHash: string,
  endpoint: string,
  maxRequests = RATE_LIMIT_MAX_REQUESTS,
  windowMinutes = RATE_LIMIT_WINDOW_MINUTES
): Promise<RateLimitResult> {
  // Prune expired entries for this IP/endpoint to keep the table compact
  await sql`
    DELETE FROM rate_limits
    WHERE ip_hash = ${ipHash}
      AND endpoint = ${endpoint}
      AND created_at < NOW() - (${windowMinutes} * INTERVAL '1 minute')
  `;

  const rows = await sql`
    SELECT COUNT(*)::int AS count
    FROM rate_limits
    WHERE ip_hash = ${ipHash}
      AND endpoint = ${endpoint}
      AND created_at >= NOW() - (${windowMinutes} * INTERVAL '1 minute')
  `;

  const currentCount = Number(rows[0]?.count ?? 0);

  if (currentCount >= maxRequests) {
    return {
      allowed: false,
      remaining: 0,
      retryAfterSeconds: windowMinutes * 60,
    };
  }

  await sql`
    INSERT INTO rate_limits (ip_hash, endpoint)
    VALUES (${ipHash}, ${endpoint})
  `;

  return {
    allowed: true,
    remaining: Math.max(0, maxRequests - currentCount - 1),
    retryAfterSeconds: 0,
  };
}

export function jsonResponse(
  body: unknown,
  status = 200,
  extraHeaders: Record<string, string> = {}
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store, no-cache, must-revalidate',
      ...extraHeaders,
    },
  });
}
