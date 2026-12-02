<?php

namespace App\Http\Controllers;

use App\Http\Requests\ContactRequest;
use App\Models\Contact;
use App\Services\ContactService;
use App\Services\TenantConnectionService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\Rule;
use Symfony\Component\HttpFoundation\Response;

final class ContactController extends Controller
{
    public function __construct(
        private readonly ContactService $contacts,
        private readonly TenantConnectionService $connections,
    ) {}

    public function index(Request $request, string $customer): JsonResponse
    {
        Gate::authorize('viewAny', Contact::class);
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

        return response()->json($this->contacts->paginate($id, $filters['search'] ?? '', $active)->withQueryString());
    }

    public function show(string $customer, string $contact): JsonResponse
    {
        Gate::authorize('viewAny', Contact::class);
        $customerId = $this->identifier($customer);
        $contactId = $this->identifier($contact);
        $this->connect();

        return response()->json($this->contacts->show($customerId, $contactId));
    }

    public function store(ContactRequest $request, string $customer): JsonResponse
    {
        $id = $this->identifier($customer);
        $this->connect();

        return response()->json($this->contacts->create($id, $request->validated()), 201);
    }

    public function update(ContactRequest $request, string $customer, string $contact): JsonResponse
    {
        $customerId = $this->identifier($customer);
        $contactId = $this->identifier($contact);
        $this->connect();

        return response()->json($this->contacts->update($customerId, $contactId, $request->validated()));
    }

    public function destroy(string $customer, string $contact): Response
    {
        Gate::authorize('create', Contact::class);
        $customerId = $this->identifier($customer);
        $contactId = $this->identifier($contact);
        $this->connect();
        $this->contacts->delete($customerId, $contactId);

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

