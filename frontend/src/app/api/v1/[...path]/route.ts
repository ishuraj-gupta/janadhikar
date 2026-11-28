import { NextRequest, NextResponse } from "next/server";

const UPSTREAM_BASE = (
  process.env.INTERNAL_API_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

async function proxyRequest(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const { path } = await context.params;
  const safeSegments = (path || []).filter(
    (seg) => seg && seg !== "." && seg !== ".." && !seg.includes("\\")
  );
  if (safeSegments.length !== (path || []).length) {
    return NextResponse.json({ detail: "Invalid API path." }, { status: 400 });
  }

  const targetUrl = new URL(`${UPSTREAM_BASE}/${safeSegments.join("/")}`);
  targetUrl.search = req.nextUrl.search;

  const headers = new Headers();
  const forwardNames = ["authorization", "content-type", "cookie", "x-csrf-token", "accept"];
  for (const name of forwardNames) {
    const val = req.headers.get(name);
    if (val) headers.set(name, val);
  }

  const clientIp =
    req.headers.get("cf-connecting-ip") ||
    req.headers.get("x-forwarded-for")?.split(",")[0]?.trim();
  if (clientIp) {
    headers.set("x-forwarded-for", clientIp);
  }

  const method = req.method.toUpperCase();
  const hasBody = !["GET", "HEAD", "OPTIONS"].includes(method);
  const body = hasBody ? await req.arrayBuffer() : undefined;

  let upstreamRes: Response;
  try {
    upstreamRes = await fetch(targetUrl.toString(), {
      method,
      headers,
      body: body && body.byteLength > 0 ? body : undefined,
      redirect: "manual",
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(
      { detail: "Backend API service is temporarily unavailable." },
      { status: 502 }
    );
  }

  const outHeaders = new Headers();
  const ct = upstreamRes.headers.get("content-type");
  if (ct) outHeaders.set("content-type", ct);
  const cc = upstreamRes.headers.get("cache-control");
  if (cc) outHeaders.set("cache-control", cc);
  const ra = upstreamRes.headers.get("retry-after");
  if (ra) outHeaders.set("retry-after", ra);

  const anyHeaders = upstreamRes.headers as Headers & { getSetCookie?: () => string[] };
  const cookies = typeof anyHeaders.getSetCookie === "function" ? anyHeaders.getSetCookie() : [];
  for (const cookieStr of cookies) {
    outHeaders.append("set-cookie", cookieStr);
  }

  const rawBody = await upstreamRes.arrayBuffer();
  return new NextResponse(rawBody, {
    status: upstreamRes.status,
    headers: outHeaders,
  });
}

export async function GET(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}

export async function POST(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}

export async function PATCH(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}

export async function PUT(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}

export async function DELETE(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}

export async function OPTIONS(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}
