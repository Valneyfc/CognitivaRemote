<?php

namespace App\Http\Controllers;

use App\Enums\TenantPermission;
use App\Enums\TenantRole;
use App\Enums\TicketStatus;
use App\Http\Requests\AssignTicketRequest;
use App\Http\Requests\StoreTicketRequest;
use App\Http\Requests\TransitionTicketRequest;
use App\Models\Customer;
use App\Models\Device;
use App\Models\TenantMembership;
use App\Models\Ticket;
use App\Models\TicketCategory;
use App\Services\TenantAuthorizationService;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use App\Services\TicketService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\Rule;

final class TicketController extends Controller
{
    public function __construct(
        private readonly TicketService $tickets,
        private readonly TenantConnectionService $connections,
        private readonly TenantContext $context,
        private readonly TenantAuthorizationService $authorization,
    ) {}

    public function index(Request $request): JsonResponse
    {
        Gate::authorize('viewAny', Ticket::class);
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::enum(TicketStatus::class)],
            'page' => ['sometimes', 'integer', 'min:1'],
        ]);
        $this->connect();
        $status = isset($filters['status']) ? TicketStatus::from($filters['status']) : null;

        return response()->json($this->tickets->paginate($filters['search'] ?? '', $status)->withQueryString());
    }

    public function show(string $ticket): JsonResponse
    {
        Gate::authorize('viewAny', Ticket::class);
        $id = $this->identifier($ticket);
        $this->connect();

        return response()->json($this->tickets->find($id));
    }

    public function store(StoreTicketRequest $request): JsonResponse
    {
        $this->connect();

        return response()->json($this->tickets->create($request->validated()), 201);
    }

    public function assign(AssignTicketRequest $request, string $ticket): JsonResponse
    {
        $id = $this->identifier($ticket);
        $data = $request->validated();
        $this->connect();

        return response()->json($this->tickets->assign($id, (int) $data['membership_id'],
            isset($data['team_id']) ? (int) $data['team_id'] : null));
    }

    public function transition(TransitionTicketRequest $request, string $ticket): JsonResponse
    {
        $id = $this->identifier($ticket);
        $data = $request->validated();
        $this->connect();

        return response()->json($this->tickets->transition($id, TicketStatus::from($data['status']), $data['note'] ?? null));
    }

    public function history(Request $request, string $ticket): JsonResponse
    {
        Gate::authorize('viewAny', Ticket::class);
        $request->validate(['page' => ['sometimes', 'integer', 'min:1']]);
        $id = $this->identifier($ticket);
        $this->connect();

        return response()->json($this->tickets->history($id)->withQueryString());
    }

    public function categories(Request $request): JsonResponse
    {
        Gate::authorize('create', Ticket::class);
        $filters = $request->validate(['search' => ['nullable', 'string', 'max:120'], 'page' => ['sometimes', 'integer', 'min:1']]);
        $search = trim($filters['search'] ?? '');
        $this->connect();

        return response()->json(TicketCategory::query()->where('is_active', true)
            ->when($search !== '', fn ($q) => $q->where('name', 'like', '%'.$search.'%'))
            ->orderBy('name')->orderBy('id')->paginate(15)->withQueryString());
    }

    public function storeCategory(Request $request): JsonResponse
    {
        Gate::authorize('manageCategories', Ticket::class);
        $data = $request->validate(['name' => ['required', 'string', 'max:120'], 'is_active' => ['sometimes', 'boolean']]);
        $this->connect();

        return response()->json($this->tickets->createCategory($data), 201);
    }

    public function technicians(Request $request): JsonResponse
    {
        $user = $request->user();
        abort_unless($user && $user->is_active && $this->authorization->allows($user, TenantPermission::TicketsAssign), 403);
        $filters = $request->validate(['search' => ['nullable', 'string', 'max:180'], 'page' => ['sometimes', 'integer', 'min:1']]);
        $search = trim($filters['search'] ?? '');

        return response()->json(TenantMembership::query()->join('users', 'users.id', '=', 'tenant_user.user_id')
            ->where('tenant_user.tenant_id', $this->context->tenant()->id)
            ->where('tenant_user.is_active', true)->where('users.is_active', true)
            ->where('tenant_user.role', TenantRole::Technician->value)
            ->when($search !== '', fn ($q) => $q->where('users.name', 'like', '%'.$search.'%'))
            ->orderBy('users.name')->orderBy('tenant_user.id')
            ->paginate(15, ['tenant_user.id as membership_id', 'users.name'])->withQueryString());
    }

    public function devices(Request $request, string $customer, ?string $branch = null): JsonResponse
    {
        Gate::authorize('create', Ticket::class);
        $filters = $request->validate(['search' => ['nullable', 'string', 'max:180'], 'page' => ['sometimes', 'integer', 'min:1']]);
        $customerId = $this->identifier($customer);
        $branchId = $branch === null ? null : $this->identifier($branch);
        $search = trim($filters['search'] ?? '');
        $this->connect();
        $owner = Customer::query()->where('is_active', true)->findOrFail($customerId);
        if ($branchId !== null) {
            $owner->branches()->where('is_active', true)->findOrFail($branchId);
        }

        return response()->json(Device::query()->where('customer_id', $customerId)->where('is_active', true)
            ->when($branchId === null, fn ($q) => $q->whereNull('branch_id'), fn ($q) => $q->where('branch_id', $branchId))
            ->when($search !== '', fn ($q) => $q->where(fn ($q) => $q->where('name', 'like', '%'.$search.'%')->orWhere('asset_tag', 'like', '%'.$search.'%')))
            ->orderBy('name')->orderBy('id')->paginate(15, ['id', 'name', 'asset_tag'])->withQueryString());
    }

    private function identifier(string $value): int
    {
        $id = filter_var($value, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
        abort_if($id === false, 404);

        return $id;
    }

    private function connect(): void
    {
        try {
            $this->connections->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503,'Ambiente individual indisponível.');
        }
    }
}

