<?php

namespace App\Http\Controllers;

use App\Enums\TenantRole;
use App\Http\Requests\TenantMembershipRequest;
use App\Models\Tenant;
use App\Models\TenantMembership;
use App\Models\User;
use App\Services\TenantMembershipService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

class TenantMembershipController extends Controller
{
    public function index(Request $request): Response
    {
        abort_unless($request->user()?->is_platform_admin, 403);

        $filters = $request->validate([
            'tenant_id' => ['nullable', 'integer', 'min:1'],
            'search' => ['nullable', 'string', 'max:180'],
            'role' => ['nullable', Rule::enum(TenantRole::class)],
            'active' => ['nullable', Rule::in(['yes', 'no'])],
            'candidate' => ['nullable', 'string', 'max:180'],
            'environment' => ['nullable', 'string', 'max:180'],
        ]);
        $filters = array_replace(['tenant_id' => null, 'search' => '', 'role' => '', 'active' => '', 'candidate' => '', 'environment' => ''], $filters);
        $available = Schema::hasTable('tenants') && Schema::hasTable('tenant_user');
        $auditReady = Schema::hasTable('audit_logs') && Schema::hasColumn('users', 'is_active');

        $memberships = $available ? TenantMembership::query()
            ->join('users', 'users.id', '=', 'tenant_user.user_id')
            ->join('tenants', 'tenants.id', '=', 'tenant_user.tenant_id')
            ->join('subscribers', 'subscribers.id', '=', 'tenants.subscriber_id')
            ->when($filters['tenant_id'], fn ($q, $v) => $q->where('tenant_user.tenant_id', $v))
            ->when($filters['role'], fn ($q, $v) => $q->where('tenant_user.role', $v))
            ->when($filters['active'], fn ($q, $v) => $q->where('tenant_user.is_active', $v === 'yes'))
            ->when($filters['search'], fn ($q, $v) => $q->where(fn ($s) => $s
                ->where('users.name', 'like', '%'.$v.'%')
                ->orWhere('subscribers.legal_name', 'like', '%'.$v.'%')))
            ->orderByDesc('tenant_user.id')
            ->paginate(20, ['tenant_user.*', 'users.name as user_name', 'subscribers.legal_name as company'])
            ->withQueryString() : null;

        $users = $available && $auditReady && $filters['candidate'] ? User::query()
            ->where('name', 'like', '%'.$filters['candidate'].'%')
            ->orderBy('name')->orderBy('id')->limit(50)->get(['id', 'name']) : [];

        $tenants = $available ? Tenant::query()
            ->join('subscribers', 'subscribers.id', '=', 'tenants.subscriber_id')
            ->when($filters['environment'], fn ($q, $v) => $q->where('subscribers.legal_name', 'like', '%'.$v.'%'))
            ->orderBy('subscribers.legal_name')->orderBy('tenants.id')->limit(50)
            ->get(['tenants.id', 'subscribers.legal_name as company']) : [];

        return Inertia::render('TenantMemberships', compact('filters', 'available', 'auditReady', 'memberships', 'users', 'tenants'));
    }

    public function store(TenantMembershipRequest $request, TenantMembershipService $service): RedirectResponse
    {
        abort_unless(Schema::hasTable('tenants') && Schema::hasTable('tenant_user'), 503);
        $data = $request->validated();
        $service->save(
            Tenant::query()->findOrFail($data['tenant_id']),
            User::query()->findOrFail($data['user_id']),
            TenantRole::from($data['role']),
            (bool) $data['is_active'],
        );

        return to_route('admin.memberships.index');
    }
}

