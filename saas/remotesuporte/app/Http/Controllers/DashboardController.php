<?php

namespace App\Http\Controllers;

use App\Enums\SubscriberStatus;
use App\Models\Plan;
use App\Models\Subscriber;
use App\Models\Tenant;
use App\Services\FinancialMetricsService;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Schema;
use Inertia\Inertia;
use Inertia\Response;

class DashboardController extends Controller
{
    public function index(Request $request, FinancialMetricsService $financialMetrics): Response
    {
        abort_unless($request->user()?->is_platform_admin, 403);

        $counts = Subscriber::query()->selectRaw('status, COUNT(*) as total')
            ->groupBy('status')->pluck('total', 'status');
        $statuses = [];
        foreach (SubscriberStatus::cases() as $status) {
            $statuses[$status->value] = (int) ($counts[$status->value] ?? 0);
        }

        // Valores de catálogo, não cobranças ou pagamentos confirmados.
        $annualCents = 0;
        Subscriber::query()->where('status', SubscriberStatus::Active->value)
            ->with('plan')->chunkById(200, function ($subscribers) use (&$annualCents) {
                foreach ($subscribers as $subscriber) {
                    $plan = $subscriber->plan;
                    if (! $plan) {
                        continue;
                    }
                    $price = $subscriber->billing_cycle === 'annual' ? $plan->annual_price : $plan->monthly_price;
                    [$whole, $fraction] = array_pad(explode('.', (string) $price, 2), 2, '00');
                    $cents = (int) $whole * 100 + (int) str_pad($fraction, 2, '0');
                    $annualCents += $subscriber->billing_cycle === 'annual' ? $cents : $cents * 12;
                }
            });

        $distribution = Subscriber::query()
            ->selectRaw('plan_id, COUNT(*) as total')->groupBy('plan_id')->get()
            ->map(fn ($row) => [
                'name' => Plan::withTrashed()->whereKey($row->plan_id)->value('name') ?? 'Plano indisponível',
                'total' => (int) $row->total,
            ])->values();

        $tenants = Schema::hasTable('tenants') ? [
            'total' => Tenant::count(),
            'ready' => Tenant::where('status', 'ready')->count(),
            'pending' => Tenant::where('status', 'pending')->count(),
        ] : null;

        return Inertia::render('Dashboard', [
            'statuses' => $statuses,
            'total' => array_sum($statuses),
            'activePlans' => Plan::where('is_active', true)->count(),
            'estimatedMrr' => round($annualCents / 1200, 2),
            'estimatedArr' => $annualCents / 100,
            'distribution' => $distribution,
            'tenants' => $tenants,
            'financial' => $financialMetrics->snapshot(),
        ]);
    }
}

