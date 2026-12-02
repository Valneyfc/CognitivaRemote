<?php

namespace App\Http\Controllers;

use App\Enums\TenantRole;
use App\Enums\TicketPriority;
use App\Models\Customer;
use App\Models\Device;
use App\Models\Ticket;
use App\Models\TicketCategory;
use App\Models\User;
use App\Services\CustomerMembershipService;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use App\Services\TicketService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\Rule;

final class CustomerPortalController extends Controller
{
    public function __construct(
        private readonly CustomerMembershipService $memberships,
        private readonly TenantConnectionService $connections,
        private readonly TenantContext $context,
        private readonly TicketService $tickets,
    ) {}

    private function customer(Request $request): Customer
    {
        $user = $request->user();
        abort_unless($user instanceof User && $user->is_active
            && $this->context->role() === TenantRole::Customer, 403);
        try {
            $this->connections->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }
        $id = $this->memberships->currentCustomerId($user);
        abort_if($id === null, 403);

        return Customer::query()->where('is_active', true)->findOrFail($id);
    }

    private function filters(Request $request): array
    {
        return $request->validate(['search' => ['nullable', 'string', 'max:120'], 'page' => ['sometimes', 'integer', 'min:1']]);
    }

    private function json(mixed $data, int $status = 200): JsonResponse
    {
        return response()->json($data, $status)->header('Cache-Control', 'private, no-store');
    }

    public function profile(Request $request): JsonResponse
    {
        $customer = $this->customer($request);

        return $this->json(['name' => $customer->legal_name]);
    }

    public function store(Request $request): JsonResponse
    {
        $this->customer($request);
        Gate::authorize('create', Ticket::class);
        $data = $request->validate([
            'customer_id' => ['prohibited'],
            'branch_id' => ['nullable', 'integer', 'min:1'],
            'device_id' => ['nullable', 'integer', 'min:1'],
            'category_id' => ['required', 'integer', 'min:1'],
            'subject' => ['required', 'string', 'max:180'],
            'description' => ['required', 'string', 'max:10000'],
            'priority' => ['sometimes', Rule::enum(TicketPriority::class)],
        ]);
        $ticket = $this->tickets->create($data);

        return $this->json(['id' => $ticket->id, 'number' => $ticket->number, 'subject' => $ticket->subject,
            'status' => $ticket->status, 'priority' => $ticket->priority, 'opened_at' => $ticket->opened_at], 201);
    }

    public function rate(Request $request, string $ticket): JsonResponse
    {
        $this->customer($request);
        $id = filter_var($ticket, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
        abort_if($id === false, 404);
        $data = $request->validate([
            'rating' => ['required', 'integer', 'between:1,5'],
            'rating_comment' => ['nullable', 'string', 'max:2000'],
        ]);
        $rated = $this->tickets->rate($id, $data);

        return $this->json(['id' => $rated->id, 'rating' => $rated->rating, 'rating_comment' => $rated->rating_comment]);
    }

    public function branches(Request $request): JsonResponse
    {
        $customer = $this->customer($request);
        $search = trim($this->filters($request)['search'] ?? '');

        return $this->json($customer->branches()->where('is_active', true)
            ->when($search !== '', fn ($q) => $q->where('name', 'like', '%'.$search.'%'))
            ->orderBy('name')->orderBy('id')->paginate(15, ['id', 'name'])->withQueryString());
    }

    public function devices(Request $request, ?string $branch = null): JsonResponse
    {
        $customer = $this->customer($request);
        $filters = $this->filters($request);
        if ($branch !== null) {
            $branch = filter_var($branch, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
            abort_if($branch === false, 404);
        } else {
            $branch = $request->validate(['branch_id' => ['nullable', 'integer', 'min:1']])['branch_id'] ?? null;
        }
        if ($branch !== null) {
            $customer->branches()->where('is_active', true)->findOrFail($branch);
        }
        $search = trim($filters['search'] ?? '');

        return $this->json(Device::query()->where('customer_id', $customer->id)->where('is_active', true)
            ->when($branch === null, fn ($q) => $q->whereNull('branch_id'), fn ($q) => $q->where('branch_id', $branch))
            ->when($search !== '', fn ($q) => $q->where('name', 'like', '%'.$search.'%'))
            ->orderBy('name')->orderBy('id')->paginate(15, ['id', 'name'])->withQueryString());
    }

    public function categories(Request $request): JsonResponse
    {
        $this->customer($request);
        $search = trim($this->filters($request)['search'] ?? '');

        return $this->json(TicketCategory::query()->where('is_active', true)
            ->when($search !== '', fn ($q) => $q->where('name', 'like', '%'.$search.'%'))
            ->orderBy('name')->orderBy('id')->paginate(15,['id', 'name'])->withQueryString());
    }
}

