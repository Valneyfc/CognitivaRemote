<?php

namespace App\Http\Controllers;

use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\ValidationException;

final class AsaasWebhookController extends Controller
{
    public function receive(Request $request): JsonResponse
    {
        abort_unless(config('asaas.webhook_enabled') === true, 503, 'Webhook não habilitado.');

        $expected = config('asaas.webhook_token');
        if (! is_string($expected) || strlen($expected) < 32 || strlen($expected) > 255) {
            abort(503, 'Webhook não configurado.');
        }
        $provided = $request->header('asaas-access-token');
        abort_unless(is_string($provided) && hash_equals($expected, $provided), 401);

        $raw = $request->getContent();
        abort_if(strlen($raw) > 65536, 413);
        $data = json_decode($raw, true);
        if (! is_array($data)) {
            throw ValidationException::withMessages(['event' => 'JSON inválido.']);
        }
        $validated = validator($data, [
            'id' => ['required', 'string', 'max:120', 'regex:/\\A[A-Za-z0-9_-]+\\z/D'],
            'event' => ['required', 'string', 'max:100', 'regex:/\\A[A-Z][A-Z0-9_]+\\z/D'],
            'payment' => ['sometimes', 'array'],
            'payment.id' => ['sometimes', 'string', 'max:120', 'regex:/\\A[A-Za-z0-9_-]+\\z/D'],
        ])->validate();

        // The raw payload is deliberately NOT persisted (PII, bank and customer data).
        $hash = hash('sha256', $raw);
        $paymentId = data_get($validated, 'payment.id');
        $record = [
            'event_id' => $validated['id'],
            'event_type' => $validated['event'],
            'payment_reference' => is_string($paymentId) ? $paymentId : null,
            'payload_hash' => $hash,
            'status' => 'received',
            'received_at' => now(),
            'created_at' => now(),
            'updated_at' => now(),
        ];

        $result = DB::transaction(function () use ($record): string {
            $inserted = DB::table('asaas_webhook_events')->insertOrIgnore($record);
            $persisted = DB::table('asaas_webhook_events')
                ->where('event_id', $record['event_id'])->first();
            if ($persisted === null || ! hash_equals($persisted->payload_hash, $record['payload_hash'])) {
                return 'conflict';
            }

            return $inserted === 1 ? 'received' : 'duplicate';
        });

        // Never acknowledge a conflicting re-use of an event ID.
        abort_if($result === 'conflict', 409, 'Evento já registrado com conteúdo divergente.');

        return response()->json(['accepted' => true, 'status' => $result], 200)
            ->header('Cache-Control', 'no-store');
    }
}

