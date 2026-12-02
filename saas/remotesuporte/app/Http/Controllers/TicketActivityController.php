<?php

namespace App\Http\Controllers;

use App\Models\Ticket;
use App\Services\TenantConnectionService;
use App\Services\TicketActivityService;
use App\Services\TicketEmailDigestService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;

final class TicketActivityController extends Controller
{
    public function __construct(
        private readonly TenantConnectionService $connection,
        private readonly TicketActivityService $activity,
    ) {}

    public function queueEmail(TicketEmailDigestService $digests): JsonResponse
    {
        Gate::authorize('viewAny', Ticket::class);
        $this->connect();

        return response()->json($digests->queueForCurrentUser(), 202)
            ->header('Cache-Control', 'private, no-store');
    }

    public function emailPreview(TicketEmailDigestService $digests): JsonResponse
    {
        Gate::authorize('viewAny', Ticket::class);
        $this->connect();

        return response()->json($digests->preview())
            ->header('Cache-Control', 'private, no-store');
    }

    public function preferences(): JsonResponse
    {
        Gate::authorize('viewAny', Ticket::class);
        $this->connect();

        return response()->json($this->activity->preferences())
            ->header('Cache-Control', 'private, no-store');
    }

    public function savePreferences(Request $request): JsonResponse
    {
        Gate::authorize('viewAny', Ticket::class);
        $input = $request->validate([
            'ticket_updates' => ['required', 'boolean'],
            'remote_consent' => ['required', 'boolean'],
            'remote_sessions' => ['required', 'boolean'],
            'email_opt_in' => ['required', 'boolean'],
        ]);
        $this->connect();

        return response()->json($this->activity->savePreferences($input))
            ->header('Cache-Control', 'private, no-store');
    }

    public function acknowledge(): JsonResponse
    {
        Gate::authorize('viewAny', Ticket::class);
        $this->connect();

        return response()->json($this->activity->acknowledge())
            ->header('Cache-Control', 'private, no-store');
    }

    public function index(): JsonResponse
    {
        Gate::authorize('viewAny', Ticket::class);
        $this->connect();

        return response()->json($this->activity->recent())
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

