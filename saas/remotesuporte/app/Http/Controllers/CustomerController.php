<?php

namespace App\Http\Controllers;

use App\Http\Requests\StoreCustomerRequest;
use App\Http\Requests\UpdateCustomerRequest;
use App\Models\Customer;
use App\Services\CustomerService;
use App\Services\TenantConnectionService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\Rule;
use Symfony\Component\HttpFoundation\Response;

final class CustomerController extends Controller
{
    public function __construct(
        private readonly CustomerService $customers,
        private readonly TenantConnectionService $connections,
    ) {}

    public function index(Request $request): JsonResponse
    {
        Gate::authorize('viewAny', Customer::class);
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::in(['active', 'inactive'])],
            'page' => ['sometimes', 'integer', 'min:1'],
        ]);
        $status = match ($filters['status'] ?? null) {
            'active' => true,'inactive' => false,default => null,
        };
        $this->connect();

        return response()->json($this->customers->paginate($filters['search'] ?? '', $status)->withQueryString());
    }

    public function show(string $customer): JsonResponse
    {
        Gate::authorize('viewAny', Customer::class);
        $this->connect();

        return response()->json(Customer::query()->findOrFail($this->identifier($customer)));
    }

    public function store(StoreCustomerRequest $request): JsonResponse
    {
        $this->connect();

        return response()->json($this->customers->create($request->validated()), 201);
    }

    public function update(UpdateCustomerRequest $request, string $customer): JsonResponse
    {
        $this->connect();

        return response()->json($this->customers->update($this->identifier($customer), $request->validated()));
    }

    public function destroy(string $customer): Response
    {
        Gate::authorize('create', Customer::class);
        $this->connect();
        $this->customers->delete($this->identifier($customer));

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

