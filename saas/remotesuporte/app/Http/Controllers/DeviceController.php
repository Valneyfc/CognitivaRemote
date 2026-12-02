<?php

namespace App\Http\Controllers;

use App\Http\Requests\DeviceRequest;
use App\Models\Customer;
use App\Models\Device;
use App\Models\DeviceCategory;
use App\Services\DeviceService;
use App\Services\TenantConnectionService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\Rule;
use Symfony\Component\HttpFoundation\Response;

final class DeviceController extends Controller
{
    public function __construct(
        private readonly DeviceService $devices,
        private readonly TenantConnectionService $connections,
    ) {}

    public function index(Request $request): JsonResponse
    {
        Gate::authorize('viewAny', Device::class);
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::in(['active', 'inactive'])],
            'page' => ['sometimes', 'integer', 'min:1'],
        ]);
        $active = match ($filters['status'] ?? null) {
            'active' => true,'inactive' => false,default => null,
        };
        $this->connect();

        return response()->json($this->devices->paginate($filters['search'] ?? '', $active)->withQueryString());
    }

    public function show(string $customer, string $device): JsonResponse
    {
        Gate::authorize('viewAny', Device::class);
        $customerId = $this->identifier($customer);
        $deviceId = $this->identifier($device);
        $this->connect();
        Customer::query()->findOrFail($customerId);

        return response()->json(Device::query()->with(['customer:id,legal_name', 'branch:id,name', 'category:id,name'])
            ->where('customer_id', $customerId)->findOrFail($deviceId));
    }

    public function store(DeviceRequest $request, string $customer): JsonResponse
    {
        $id = $this->identifier($customer);
        $this->connect();

        return response()->json($this->devices->create($id, $request->validated()), 201);
    }

    public function update(DeviceRequest $request, string $customer, string $device): JsonResponse
    {
        $customerId = $this->identifier($customer);
        $deviceId = $this->identifier($device);
        $this->connect();

        return response()->json($this->devices->update($customerId, $deviceId, $request->validated()));
    }

    public function destroy(string $customer, string $device): Response
    {
        Gate::authorize('create', Device::class);
        $customerId = $this->identifier($customer);
        $deviceId = $this->identifier($device);
        $this->connect();
        $this->devices->delete($customerId, $deviceId);

        return response()->noContent();
    }

    public function categories(Request $request): JsonResponse
    {
        Gate::authorize('viewAny', Device::class);
        $filters = $request->validate(['search' => ['nullable', 'string', 'max:120'], 'page' => ['sometimes', 'integer', 'min:1']]);
        $search = trim($filters['search'] ?? '');
        $this->connect();

        return response()->json(DeviceCategory::query()->where('is_active', true)
            ->when($search !== '', fn ($q) => $q->where('name', 'like', '%'.$search.'%'))
            ->orderBy('name')->orderBy('id')->paginate(15)->withQueryString());
    }

    public function storeCategory(Request $request): JsonResponse
    {
        Gate::authorize('create', Device::class);
        $data = $request->validate(['name' => ['required', 'string', 'max:120'], 'is_active' => ['sometimes', 'boolean']]);
        $this->connect();

        return response()->json($this->devices->createCategory($data), 201);
    }

    public function manageCategories(Request $request): JsonResponse
    {
        Gate::authorize('create', Device::class);
        $filters = $request->validate(['search' => ['nullable', 'string', 'max:120'], 'page' => ['sometimes', 'integer', 'min:1']]);
        $search = trim($filters['search'] ?? '');
        $this->connect();

        return response()->json(DeviceCategory::query()->withCount('devices')
            ->when($search !== '', fn ($q) => $q->where('name', 'like', '%'.$search.'%'))
            ->orderBy('name')->orderBy('id')->paginate(15)->withQueryString());
    }

    public function updateCategory(Request $request, string $category): JsonResponse
    {
        Gate::authorize('create', Device::class);
        $data = $request->validate(['name' => ['required', 'string', 'max:120'], 'is_active' => ['sometimes', 'boolean']]);
        $id = $this->identifier($category);
        $this->connect();

        return response()->json($this->devices->updateCategory($id, $data));
    }

    public function destroyCategory(string $category): Response
    {
        Gate::authorize('create', Device::class);
        $id = $this->identifier($category);
        $this->connect();
        $this->devices->deleteCategory($id);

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

