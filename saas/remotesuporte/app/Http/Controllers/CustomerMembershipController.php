<?php

namespace App\Http\Controllers;

use App\Enums\TenantRole;
use App\Models\Customer;
use App\Models\TenantMembership;
use App\Services\CustomerMembershipService;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Illuminate\Support\Facades\Gate;

final class CustomerMembershipController extends Controller
{
    public function __construct(
        private readonly CustomerMembershipService $memberships,
        private readonly TenantConnectionService $connections,
        private readonly TenantContext $context,
    ) {}

    private function authorizeAdmin(): void
    {
        Gate::authorize('create', Customer::class);
        abort_unless($this->context->role() === TenantRole::Admin, 403);
    }

    private function connect(): void
    {
        try {
            $this->connections->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }
    }

    private function identifier(string $value): int
    {
        $id = filter_var($value, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
        abort_if($id === false, 404);

        return $id;
    }

    public function index(Request $request, string $customer): JsonResponse
    {
        $this->authorizeAdmin();
        $request->validate(['page' => ['sometimes', 'integer', 'min:1']]);
        $id = $this->identifier($customer);
        $this->connect();

        return response()->json($this->memberships->paginate($id)->withQueryString())
            ->header('Cache-Control', 'private, no-store');
    }

    public function store(Request $request, string $customer): JsonResponse
    {
        $this->authorizeAdmin();
        $id = $this->identifier($customer);
        $data = $request->validate(['membership_id' => ['required', 'integer', 'min:1']]);
        $this->connect();

        return response()->json($this->memberships->link($id, (int) $data['membership_id']), 201)
            ->header('Cache-Control', 'private, no-store');
    }

    public function destroy(string $customer, string $membership): Response
    {
        $this->authorizeAdmin();
        $id = $this->identifier($customer);
        $memberId = $this->identifier($membership);
        $this->connect();
        $this->memberships->unlink($id, $memberId);

        return response()->noContent()->header('Cache-Control', 'private, no-store');
    }

    public function eligible(Request $request): JsonResponse
    {
        $this->authorizeAdmin();
        $filters = $request->validate(['search' => ['nullable', 'string', 'max:120'], 'page' => ['sometimes', 'integer', 'min:1']]);
        $search = trim($filters['search'] ?? '');
        $rows = TenantMembership::query()->join('users', 'users.id', '=', 'tenant_user.user_id')
            ->where('tenant_user.tenant_id', $this->context->tenant()->id)
            ->where('tenant_user.role', TenantRole::Customer->value)
            ->where('tenant_user.is_active', true)->where('users.is_active', true)
            ->when($search !== '', fn ($q) => $q->where('users.name', 'like', '%'.$search.'%'))
            ->orderBy('users.name')->orderBy('tenant_user.id')
            ->paginate(15, ['tenant_user.id as membership_id', 'users.name'])->withQueryString();

        return response()->json($rows)->header('Cache-Control','private, no-store');
    }
}

