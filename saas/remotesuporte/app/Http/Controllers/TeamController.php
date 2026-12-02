<?php

namespace App\Http\Controllers;

use App\Enums\TenantRole;
use App\Http\Requests\TeamMemberRequest;
use App\Http\Requests\TeamRequest;
use App\Models\Team;
use App\Models\TenantMembership;
use App\Models\User;
use App\Services\TeamService;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Symfony\Component\HttpFoundation\Response;

final class TeamController extends Controller
{
    public function __construct(
        private readonly TeamService $teams,
        private readonly TenantConnectionService $connections,
        private readonly TenantContext $context,
    ) {}

    public function index(Request $request): JsonResponse
    {
        Gate::authorize('viewAny', Team::class);
        $filters = $request->validate(['search' => ['nullable', 'string', 'max:180'], 'page' => ['sometimes', 'integer', 'min:1']]);
        $this->connect();

        return response()->json($this->teams->paginate($filters['search'] ?? '')->withQueryString());
    }

    public function show(string $team): JsonResponse
    {
        Gate::authorize('viewAny', Team::class);
        $this->connect();

        return response()->json(Team::query()->withCount('members')->findOrFail($this->identifier($team)));
    }

    public function store(TeamRequest $request): JsonResponse
    {
        $this->connect();

        return response()->json($this->teams->create($request->validated()), 201);
    }

    public function update(TeamRequest $request, string $team): JsonResponse
    {
        $this->connect();

        return response()->json($this->teams->update($this->identifier($team), $request->validated()));
    }

    public function destroy(string $team): Response
    {
        Gate::authorize('create', Team::class);
        $this->connect();
        $this->teams->delete($this->identifier($team));

        return response()->noContent();
    }

    public function members(Request $request, string $team): JsonResponse
    {
        Gate::authorize('viewAny', Team::class);
        $request->validate(['page' => ['sometimes', 'integer', 'min:1']]);
        $this->connect();
        $page = Team::query()->findOrFail($this->identifier($team))->members()->orderBy('id')->paginate(15);
        $ids = $page->getCollection()->pluck('membership_id');
        $memberships = TenantMembership::query()->where('tenant_id', $this->context->tenant()->id)
            ->whereIn('id', $ids)->get()->keyBy('id');
        $users = User::query()->whereIn('id', $memberships->pluck('user_id'))->get(['id', 'name', 'is_active'])->keyBy('id');
        $page->through(function ($member) use ($memberships, $users) {
            $membership = $memberships->get($member->membership_id);
            $user = $membership ? $users->get($membership->user_id) : null;
            $eligible = $membership && $user && $membership->is_active && $user->is_active
                && in_array($membership->role, [TenantRole::Technician, TenantRole::Supervisor], true);

            return ['membership_id' => $member->membership_id, 'name' => $user?->name,
                'role' => $membership?->role?->value, 'eligible' => (bool) $eligible];
        });

        return response()->json($page);
    }

    public function eligible(Request $request): JsonResponse
    {
        Gate::authorize('create', Team::class);
        $filters = $request->validate(['search' => ['nullable', 'string', 'max:180'], 'page' => ['sometimes', 'integer', 'min:1']]);
        $tenantId = $this->context->tenant()->id;
        $search = trim($filters['search'] ?? '');
        $page = TenantMembership::query()->join('users', 'users.id', '=', 'tenant_user.user_id')
            ->where('tenant_user.tenant_id', $tenantId)->where('tenant_user.is_active', true)
            ->where('users.is_active', true)->whereIn('tenant_user.role', [TenantRole::Technician->value, TenantRole::Supervisor->value])
            ->when($search !== '', fn ($q) => $q->where('users.name', 'like', '%'.$search.'%'))
            ->orderBy('users.name')->orderBy('tenant_user.id')
            ->paginate(15, ['tenant_user.id as membership_id', 'users.name', 'tenant_user.role']);

        return response()->json($page->withQueryString());
    }

    public function add(TeamMemberRequest $request, string $team): JsonResponse
    {
        $this->connect();
        $member = $this->teams->addMember($this->identifier($team), (int) $request->validated('membership_id'));

        return response()->json($member, $member->wasRecentlyCreated ? 201 : 200);
    }

    public function remove(string $team, string $membership): Response
    {
        Gate::authorize('create', Team::class);
        $this->connect();
        $this->teams->removeMember($this->identifier($team), $this->identifier($membership));

        return response()->noContent();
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

