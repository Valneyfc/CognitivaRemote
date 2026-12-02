<?php

namespace App\Http\Controllers;

use App\Models\Customer;
use App\Models\Team;
use App\Models\TenantMembership;
use App\Models\Ticket;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use App\Services\TenantReportExportService;
use App\Services\TenantReportService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;
use Symfony\Component\HttpFoundation\StreamedResponse;

final class TenantReportController extends Controller
{
    public function __construct(
        private readonly TenantReportService $reports,
        private readonly TenantConnectionService $connections,
    ) {}

    private function connect(): void
    {
        try {
            $this->connections->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }
    }

    private function json(mixed $data): JsonResponse
    {
        return response()->json($data)->header('Cache-Control', 'private, no-store');
    }

    public function options(Request $request, ?string $group = null): JsonResponse
    {
        $this->reports->authorize();
        if ($group !== null) {
            $request->merge(['group' => $group]);
        }
        $data = $request->validate([
            'group' => ['required', Rule::in(['customer', 'technician', 'team'])],
            'search' => ['nullable', 'string', 'max:120'],
            'page' => ['sometimes', 'integer', 'min:1'],
        ]);
        $this->connect();
        $search = trim($data['search'] ?? '');
        $group = $data['group'];
        if ($group === 'technician') {
            $query = TenantMembership::query()->join('users', 'users.id', '=', 'tenant_user.user_id')
                ->where('tenant_user.tenant_id', app(TenantContext::class)->tenant()->id)
                ->where(function ($q) {
                    $q->where('tenant_user.role', 'technician')->orWhereIn('tenant_user.id',
                        Ticket::query()->whereNotNull('assigned_membership_id')->distinct()->pluck('assigned_membership_id'));
                })
                ->when($search !== '', fn ($q) => $q->where('users.name', 'like', '%'.$search.'%'))
                ->select(['tenant_user.id as id', 'users.name as name'])->orderBy('users.name')->orderBy('tenant_user.id');
        } else {
            $query = $group === 'customer' ? Customer::withTrashed() : Team::withTrashed();
            $column = $group === 'customer' ? 'legal_name' : 'name';
            $query->when($search !== '', fn ($q) => $q->where($column, 'like', '%'.$search.'%'))
                ->select(['id', $column.' as name'])->orderBy($column)->orderBy('id');
        }

        return $this->json($query->toBase()->paginate(15));
    }

    public function summary(Request $request): JsonResponse
    {
        $filters = $this->reports->filters($request->query());
        $this->connect();

        return $this->json($this->reports->summary($filters));
    }

    public function export(Request $request, TenantReportExportService $export): StreamedResponse
    {
        $filters = $this->reports->filters($request->query());
        $this->connect();

        return $export->export($filters);
    }

    public function exportGroups(Request $request, TenantReportExportService $export): StreamedResponse
    {
        $filters = $this->reports->filters($request->query());
        $data = $request->validate(['group' => ['required', Rule::in(['customer', 'technician', 'team'])]]);
        $this->connect();

        return $export->groups($filters, $data['group']);
    }

    public function exportInventory(Request $request, TenantReportExportService $export): StreamedResponse
    {
        $this->reports->authorize();
        $data = $request->validate([
            'group' => ['required', Rule::in(['customer', 'category'])],
            'customer_id' => ['nullable', 'integer', 'min:1'],
        ]);
        $this->connect();

        return $export->groups($data, $data['group'], true);
    }

    public function breakdown(Request $request): JsonResponse
    {
        $this->reports->authorize();
        $data = $request->validate([
            'group' => ['required', Rule::in(['customer', 'technician', 'team'])],
            'page' => ['sometimes', 'integer', 'min:1'],
        ]);
        $filters = $this->reports->filters($request->query());
        $this->connect();

        return $this->json($this->reports->breakdown($filters, $data['group'])->withQueryString());
    }

    public function inventory(Request $request): JsonResponse
    {
        $this->reports->authorize();
        $data = $request->validate([
            'group' => ['required', Rule::in(['customer', 'category'])],
            'customer_id' => ['nullable', 'integer', 'min:1'],
            'page' => ['sometimes', 'integer', 'min:1'],
        ]);
        $this->connect();

        return $this->json($this->reports->inventory($data,$data['group'])->withQueryString());
    }
}

