<?php

namespace App\Http\Controllers;

use App\Enums\TenantStatus;
use App\Models\Subscriber;
use App\Models\Tenant;
use App\Services\TenantRegistrationService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\Rule;

class TenantController extends Controller
{
    public function index(Request $request): JsonResponse
    {
        Gate::authorize('viewAny', Tenant::class);
        $filters = $request->validate([
            'status' => ['nullable', Rule::enum(TenantStatus::class)],
            'subscriber_id' => ['nullable', 'integer', 'min:1'],
        ]);

        $tenants = Tenant::query()
            ->with('subscriber:id,legal_name,status')
            ->when($filters['status'] ?? null, fn ($q, $status) => $q->where('status', $status))
            ->when($filters['subscriber_id'] ?? null, fn ($q, $id) => $q->where('subscriber_id', $id))
            ->orderByDesc('id')->paginate(15)->withQueryString();

        return response()->json($tenants);
    }

    public function store(Request $request, TenantRegistrationService $registration): JsonResponse
    {
        Gate::authorize('create', Tenant::class);
        $data = $request->validate([
            'subscriber_id' => ['required', 'integer', Rule::exists('subscribers', 'id')->whereNull('deleted_at')],
        ]);

        $tenant = $registration->register(Subscriber::query()->findOrFail($data['subscriber_id']));

        return response()->json([
            'id' => $tenant->getKey(),
            'subscriber_id' => $tenant->subscriber_id,
            'database_name' => $tenant->database_name,
            'status' => $tenant->status->value,
        ], 200);
    }
}

