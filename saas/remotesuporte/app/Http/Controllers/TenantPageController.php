<?php

namespace App\Http\Controllers;

use App\Enums\TenantStatus;
use App\Models\Subscriber;
use App\Models\Tenant;
use App\Services\TenantRegistrationService;
use App\Services\TenantCommercialImpactService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

class TenantPageController extends Controller
{
    public function index(Request $request, TenantCommercialImpactService $impact): Response
    {
        Gate::authorize('viewAny', Tenant::class);
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::enum(TenantStatus::class)],
        ]);

        $available = Schema::hasTable('tenants') && Schema::hasTable('tenant_user');
        $search = $filters['search'] ?? '';
        $status = $filters['status'] ?? '';

        $tenants = $available ? Tenant::query()
            ->with(['subscriber' => fn ($q) => $q->withTrashed()
                ->select(['id', 'legal_name', 'status', 'trial_ends_at', 'deleted_at'])
                ->with(['subscriptions:id,subscriber_id,status'])])
            ->withCount(['users as active_memberships_count' => fn ($q) => $q->where('tenant_user.is_active', true)])
            ->when($search !== '', fn ($q) => $q->whereHas('subscriber', fn ($s) => $s->where('legal_name', 'like', '%'.$search.'%')))
            ->when($status !== '', fn ($q) => $q->where('status', $status))
            ->orderByDesc('id')->paginate(15)->withQueryString() : null;
        if ($tenants !== null) {
            $tenants->getCollection()->transform(function (Tenant $tenant) use ($impact): Tenant {
                $tenant->setAttribute('commercial_impact', $impact->assess($tenant));

                return $tenant;
            });
        }

        return Inertia::render('Tenants', [
            'available' => $available,
            'filters' => ['search' => $search, 'status' => $status],
            'tenants' => $tenants,
            'eligible' => $available ? Subscriber::query()->whereDoesntHave('tenant')
                ->where(function ($q) {
                    $q->where('status', 'active')->orWhere(function ($q) {
                        $q->where('status', 'trial')->whereDate('trial_ends_at', '>=', now('America/Fortaleza')->toDateString());
                    });
                })->orderBy('legal_name')->get(['id', 'legal_name']) : [],
        ]);
    }

    public function store(Request $request, TenantRegistrationService $registration): RedirectResponse
    {
        Gate::authorize('create', Tenant::class);
        abort_unless(Schema::hasTable('tenants') && Schema::hasTable('tenant_user'), 503);
        $data = $request->validate([
            'subscriber_id' => ['required', 'integer', Rule::exists('subscribers', 'id')->whereNull('deleted_at')],
        ]);
        $registration->register(Subscriber::query()->findOrFail($data['subscriber_id']));

        return to_route('admin.environments.index');
    }
}

