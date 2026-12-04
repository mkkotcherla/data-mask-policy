import { NextResponse } from 'next/server.js';
import { sample, sanitizedEvent } from '../../../masking.mjs';

export async function GET() {
  try {
    return NextResponse.json(sanitizedEvent(sample));
  } catch {
    return NextResponse.json({ error: 'masking-failed' }, { status: 500 });
  }
}
