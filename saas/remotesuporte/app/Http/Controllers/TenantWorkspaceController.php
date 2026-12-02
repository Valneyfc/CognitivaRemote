<?php

namespace App\Http\Controllers;

use App\Enums\TenantRole;
use App\Models\Customer;
use App\Models\Device;
use App\Models\Team;
use App\Models\Ticket;
use App\Services\TenantBrandingService;
use App\Services\TenantConnectionService;
use App\Services\TenantContext;
use App\Services\TenantDashboardService;
use App\Services\TenantReportService;
use App\Services\TenantWorkspaceProps;
use Illuminate\Database\QueryException;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\Gate;
use Inertia\Inertia;
use Inertia\Response;

final class TenantWorkspaceController extends Controller
{
    public function dashboard(TenantContext $context): Response
    {
        Gate::authorize('tenant.dashboard.view');

        return Inertia::render('TenantDashboard', $this->props($context));
    }

    public function metrics(TenantDashboardService $dashboard, TenantConnectionService $connections): JsonResponse
    {
        Gate::authorize('tenant.dashboard.view');
        try {
            $connections->open();

            return response()->json($dashboard->metrics())->header('Cache-Control', 'private, no-store');
        } catch (QueryException|\RuntimeException|\LogicException $exception) {
            return response()->json(['message' => 'Indicadores temporariamente indisponíveis.'], 503)->header('Cache-Control', 'private, no-store');
        } finally {
            $connections->close();
        }
    }

    public function customers(TenantContext $context): Response
    {
        Gate::authorize('viewAny', Customer::class);

        return Inertia::render('Customers', $this->props($context));
    }

    public function teams(TenantContext $context): Response
    {
        Gate::authorize('viewAny', Team::class);

        return Inertia::render('Teams', $this->props($context));
    }

    public function devices(TenantContext $context): Response
    {
        Gate::authorize('viewAny', Device::class);

        return Inertia::render('Devices', $this->props($context));
    }

    public function portal(TenantContext $context): Response
    {
        abort_unless($context->role() === TenantRole::Customer, 403);
        Gate::authorize('viewAny', Ticket::class);

        return Inertia::render('CustomerPortal', $this->props($context));
    }

    public function tickets(TenantContext $context): Response
    {
        Gate::authorize('viewAny', Ticket::class);
        if ($context->role() === TenantRole::Customer) {
            return Inertia::render('CustomerPortal', $this->props($context));
        }

        return Inertia::render('Tickets', $this->props($context));
    }

    public function reports(TenantContext $context, TenantReportService $reports): Response
    {
        $reports->authorize();

        return Inertia::render('Reports', $this->props($context));
    }

    public function settings(TenantContext $context, TenantBrandingService $branding): Response
    {
        $branding->authorize();

        return Inertia::render('TenantSettings', $this->props($context));
    }

    private function props(TenantContext $context): array
    {
        return app(TenantWorkspaceProps::class)->forContext($context);
    }
}

