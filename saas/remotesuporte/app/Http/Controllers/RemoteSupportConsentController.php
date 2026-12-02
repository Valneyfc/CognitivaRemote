<?php

namespace App\Http\Controllers;

use App\Services\RemoteSupportConsentService;
use App\Services\RemoteSupportConnectionPreparationService;
use App\Services\TenantConnectionService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

final class RemoteSupportConsentController extends Controller
{
    public function __construct(
        private readonly TenantConnectionService $connection,
        private readonly RemoteSupportConsentService $consent,
    ) {}

    public function show(int $ticket): JsonResponse
    {
        $this->connect();

        return response()->json($this->consent->status($ticket))->header('Cache-Control', 'private, no-store');
    }

    public function request(int $ticket): JsonResponse
    {
        $this->connect();

        return response()->json($this->consent->request($ticket))->header('Cache-Control', 'private, no-store');
    }

    public function respond(Request $request, int $ticket): JsonResponse
    {
        $validated = $request->validate([
            'approved' => ['required', 'boolean'],
        ]);
        $this->connect();

        return response()->json($this->consent->respond($ticket, (bool) $validated['approved']))
            ->header('Cache-Control', 'private, no-store');
    }

    public function revoke(int $ticket): JsonResponse
    {
        $this->connect();

        return response()->json($this->consent->revoke($ticket))->header('Cache-Control', 'private, no-store');
    }

    public function connection(int $ticket, RemoteSupportConnectionPreparationService $preparation): JsonResponse
    {
        $this->connect();

        return response()->json($preparation->prepare($ticket))->header('Cache-Control', 'private, no-store');
    }

    private function connect(): void
    {
        try {
            $this->connection->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }
    }
}

