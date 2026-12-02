<?php

namespace App\Http\Controllers;

use App\Http\Requests\RustDeskIntegrationRequest;
use App\Models\RustDeskIntegration;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use App\Services\TenantWorkspaceProps;
use App\Services\TenantOperationAuditService;
use Illuminate\Support\Facades\DB;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Schema;
use Inertia\Inertia;

class RustDeskIntegrationController extends Controller
{
    public function __construct(
        private readonly TenantConnectionService $connection
    ) {}

    private function openDatabase(): void
    {
        try {
            $this->connection->open();
        } catch (\RuntimeException|\LogicException) {
            abort(503, 'Ambiente individual indisponível.');
        }

        abort_unless(
            Schema::connection('tenant')->hasTable('rustdesk_integrations'),
            503,
            'O módulo RustDesk ainda não está disponível neste ambiente.'
        );
    }

    public function index(Request $request)
    {
        Gate::authorize('viewAny', RustDeskIntegration::class);

        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:120'],
        ]);

        $this->openDatabase();

        $integrations = RustDeskIntegration::query()
            ->when(
                $filters['search'] ?? null,
                fn ($query, $search) => $query->where(
                    'name',
                    'like',
                    '%'.$search.'%'
                )
            )
            ->orderByDesc('id')
            ->paginate(15)
            ->withQueryString();

        return Inertia::render('RustDeskIntegrations', [
            'integrations' => $integrations,
            'filters' => $filters,
            ...app(TenantWorkspaceProps::class)->forContext(app(TenantContext::class)),
        ]);
    }

    public function store(RustDeskIntegrationRequest $request)
    {
        Gate::authorize('create', RustDeskIntegration::class);

        $this->openDatabase();

        DB::connection('tenant')->transaction(function () use ($request): void {
            $record = RustDeskIntegration::create($request->validated());
            app(TenantOperationAuditService::class)->record('rustdesk.created', [], [
                'id' => (int) $record->id,
                'status' => $record->status->value,
                'edition' => $record->edition->value,
            ]);
        }, 3);

        return back()->with(
            'success',
            'Infraestrutura cadastrada com sucesso.'
        );
    }

    public function update(
        RustDeskIntegrationRequest $request,
        int $integration
    ) {
        Gate::authorize('viewAny', RustDeskIntegration::class);

        $this->openDatabase();

        DB::connection('tenant')->transaction(function () use ($integration, $request): void {
            $record = RustDeskIntegration::query()->lockForUpdate()->findOrFail($integration);
            Gate::authorize('update', $record);
            $before = ['id' => (int) $record->id, 'status' => $record->status->value, 'edition' => $record->edition->value];
            $record->update($request->validated());
            if ($record->wasChanged()) {
                app(TenantOperationAuditService::class)->record('rustdesk.updated', $before, [
                    'id' => (int) $record->id,
                    'status' => $record->status->value,
                    'edition' => $record->edition->value,
                ]);
            }
        }, 3);

        return back()->with(
            'success',
            'Infraestrutura atualizada com sucesso.'
        );
    }

    public function destroy(int $integration)
    {
        Gate::authorize('viewAny', RustDeskIntegration::class);

        $this->openDatabase();

        DB::connection('tenant')->transaction(function () use ($integration): void {
            $record = RustDeskIntegration::query()->lockForUpdate()->findOrFail($integration);
            Gate::authorize('delete', $record);
            app(TenantOperationAuditService::class)->record('rustdesk.deleted', [
                'id' => (int) $record->id,
                'status' => $record->status->value,
                'edition' => $record->edition->value,
            ], []);
            $record->delete();
        }, 3);

        return back()->with(
            'success',
            'Infraestrutura removida com sucesso.'
        );
    }
}

