<?php

namespace App\Http\Controllers;

use App\Services\RemoteSupportSessionReportService;
use App\Services\TenantConnectionService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

final class RemoteSupportSessionReportController extends Controller
{
    public function __construct(
        private readonly TenantConnectionService $connection,
        private readonly RemoteSupportSessionReportService $reports,
    ) {}

    public function show(int $ticket): JsonResponse
    {
        $this->connect();

        return response()->json($this->reports->status($ticket))
            ->header('Cache-Control', 'private, no-store');
    }

    public function begin(Request $request, int $ticket): JsonResponse
    {
        $request->validate(['confirmed' => ['required', 'accepted']]);
        $this->connect();

        return response()->json($this->reports->begin($ticket))
            ->header('Cache-Control', 'private, no-store');
    }

    public function finish(Request $request, int $ticket): JsonResponse
    {
        $data = $request->validate(['summary' => ['required', 'string', 'max:2000']]);
        $this->connect();

        return response()->json($this->reports->finish($ticket, $data['summary']))
            ->header('Cache-Control', 'private, no-store');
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

