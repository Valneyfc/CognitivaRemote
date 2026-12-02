<?php

namespace App\Http\Controllers;

use App\Http\Requests\BranchRequest;
use App\Models\Branch;
use App\Services\BranchService;
use App\Services\TenantConnectionService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\Rule;
use Symfony\Component\HttpFoundation\Response;

final class BranchController extends Controller
{
    public function __construct(
        private readonly BranchService $branches,
        private readonly TenantConnectionService $connections,
    ) {}

    public function index(Request $request, string $customer): JsonResponse
    {
        Gate::authorize('viewAny', Branch::class);
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::in(['active', 'inactive'])],
            'page' => ['sometimes', 'integer', 'min:1'],
        ]);
        $active = match ($filters['status'] ?? null) {
            'active' => true, 'inactive' => false, default => null,
        };
        $id = $this->identifier($customer);
        $this->connect();

        return response()->json($this->branches->paginate($id, $filters['search'] ?? '', $active)->withQueryString());
    }

    public function show(string $customer, string $branch): JsonResponse
    {
        Gate::authorize('viewAny', Branch::class);
        $customerId = $this->identifier($customer);
        $branchId = $this->identifier($branch);
        $this->connect();

        return response()->json($this->branches->show($customerId, $branchId));
    }

    public function store(BranchRequest $request, string $customer): JsonResponse
    {
        $id = $this->identifier($customer);
        $this->connect();

        return response()->json($this->branches->create($id, $request->validated()), 201);
    }

    public function update(BranchRequest $request, string $customer, string $branch): JsonResponse
    {
        $customerId = $this->identifier($customer);
        $branchId = $this->identifier($branch);
        $this->connect();

        return response()->json($this->branches->update($customerId, $branchId, $request->validated()));
    }

    public function destroy(string $customer, string $branch): Response
    {
        Gate::authorize('create', Branch::class);
        $customerId = $this->identifier($customer);
        $branchId = $this->identifier($branch);
        $this->connect();
        $this->branches->delete($customerId, $branchId);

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
            abort(503, 'Ambiente individual indisponível.');
        }
    }
}

