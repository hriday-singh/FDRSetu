import { describe, it, expect, vi, beforeEach } from 'vitest'
import { ApiClient, ApiClientError } from '../api/client'

describe('ApiClient', () => {
  let client: ApiClient

  beforeEach(() => {
    vi.restoreAllMocks()
    client = new ApiClient()
  })

  it('stores and attaches access token in Authorization header', async () => {
    client.setAccessToken('mock_token_abc123')
    expect(client.getAccessToken()).toBe('mock_token_abc123')

    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ status: 'ok' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    )

    await client.request('/status')

    expect(fetchSpy).toHaveBeenCalledTimes(1)
    const callArgs = fetchSpy.mock.calls[0]
    const headers = callArgs[1]?.headers as Headers
    expect(headers.get('Authorization')).toBe('Bearer mock_token_abc123')
  })

  it('extracts structured ApiErrorEnvelope with request_id on non-ok responses', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: {
            code: 'RECORD_NOT_FOUND',
            message: 'Instrument #999 not found',
            details: { id: 999 },
            request_id: 'req_test_8819',
          },
        }),
        {
          status: 404,
          headers: { 'Content-Type': 'application/json' },
        }
      )
    )

    try {
      await client.request('/cases/999')
      expect.fail('Should have thrown ApiClientError')
    } catch (err: unknown) {
      expect(err).toBeInstanceOf(ApiClientError)
      const apiErr = err as ApiClientError
      expect(apiErr.message).toBe('Instrument #999 not found')
      expect(apiErr.code).toBe('RECORD_NOT_FOUND')
      expect(apiErr.requestId).toBe('req_test_8819')
    }
  })

  it('triggers token refresh and retries original request upon encountering 401', async () => {
    client.setAccessToken('expired_token')

    const fetchSpy = vi.spyOn(globalThis, 'fetch')
      // 1. Initial request fails with 401
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: 'Token expired' }), {
          status: 401,
          headers: { 'Content-Type': 'application/json' },
        })
      )
      // 2. Refresh call succeeds with new token
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            access_token: 'fresh_token_xyz789',
            token_type: 'bearer',
          }),
          {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          }
        )
      )
      // 3. Retry of original request succeeds
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ data: 'recovered_case_info' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      )

    const result = await client.request<{ data: string }>('/cases/1')

    expect(result.data).toBe('recovered_case_info')
    expect(client.getAccessToken()).toBe('fresh_token_xyz789')
    expect(fetchSpy).toHaveBeenCalledTimes(3)
  })

  it('serializes correctCaseField payload matching backend CorrectionIn schema', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ id: 1, field_name: 'ifsc', raw_text: 'SIMB0169304' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    )

    await client.correctCaseField(1, 'ifsc', 'SIMB0169304', 'manual branch check', 42)

    expect(fetchSpy).toHaveBeenCalledTimes(1)
    const callArgs = fetchSpy.mock.calls[0]
    expect(callArgs[0]).toBe('http://localhost:8000/api/v1/cases/1/fields/ifsc/correct')
    expect(JSON.parse(callArgs[1]?.body as string)).toEqual({
      document_id: 42,
      value: 'SIMB0169304',
      reason: 'manual branch check',
    })
  })

  it('serializes approveRelease payload matching backend ReasonIn schema', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ id: 1, status: 'approved' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    )

    await client.approveRelease(1, 'All bureau clearances confirmed')

    expect(fetchSpy).toHaveBeenCalledTimes(1)
    const callArgs = fetchSpy.mock.calls[0]
    expect(callArgs[0]).toBe('http://localhost:8000/api/v1/release/1/approve')
    expect(JSON.parse(callArgs[1]?.body as string)).toEqual({
      reason: 'All bureau clearances confirmed',
    })
  })
})
