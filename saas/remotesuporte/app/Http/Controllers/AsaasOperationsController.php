<?php

namespace App\Http\Controllers;

use App\Models\Subscriber;
use App\Services\AsaasUnknownRecoveryService;
use App\Services\AsaasPaymentDiscrepancyService;
use App\Services\AsaasRefundReviewService;
use App\Services\AsaasRefundLedgerService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

/**
 * Monitoramento do Asaas no banco central. Nenhuma alteração ou consulta externa.
 */
final class AsaasOperationsController extends Controller
{
    public function reconcileRefunds(Request $request, int $invoice, AsaasRefundLedgerService $service): RedirectResponse
    {
        Gate::authorize('viewAny', Subscriber::class);
        $request->validate(['verified' => ['accepted']]);
        try {
            $service->reconcile($invoice);
        } catch (\RuntimeException $exception) {
            return back()->withErrors(['recovery' => $exception->getMessage()]);
        }

        return to_route('admin.asaas.operations', ['section' => 'refunds'])
            ->with('success', 'Estornos concluídos lançados no razão auxiliar, sem alterar pagamentos.');
    }

    public function inspectRefunds(Request $request, int $invoice, AsaasRefundReviewService $service): RedirectResponse
    {
        Gate::authorize('viewAny', Subscriber::class);
        $request->validate(['verified' => ['accepted']]);
        try {
            $service->inspect($invoice);
        } catch (\RuntimeException $exception) {
            return back()->withErrors(['recovery' => $exception->getMessage()]);
        }

        return to_route('admin.asaas.operations', ['section' => 'refunds'])
            ->with('success', 'Histórico de estornos consultado, sem alteração financeira.');
    }

    public function inspectPayment(Request $request, int $invoice, AsaasPaymentDiscrepancyService $service): RedirectResponse
    {
        Gate::authorize('viewAny', Subscriber::class);
        $request->validate(['verified' => ['accepted']]);
        try {
            $service->inspect($invoice);
        } catch (\RuntimeException $exception) {
            return back()->withErrors(['recovery' => $exception->getMessage()]);
        }

        return to_route('admin.asaas.operations', ['section' => 'discrepancies'])
            ->with('success', 'Situação registrada para revisão, sem alterar a fatura ou pagamento.');
    }

    public function recover(Request $request, string $type, int $attempt, AsaasUnknownRecoveryService $service): RedirectResponse
    {
        Gate::authorize('viewAny', Subscriber::class);
        abort_unless(in_array($type, ['customers', 'charges'], true), 404);
        $request->validate(['verified' => ['accepted']]);

        try {
            if ($type === 'customers') {
                $service->recoverCustomer($attempt);
            } else {
                $service->recoverCharge($attempt);
            }
        } catch (\RuntimeException $exception) {
            return back()->withErrors(['recovery' => $exception->getMessage()]);
        }

        return to_route('admin.asaas.operations', ['section' => $type])
            ->with('success', 'Vínculo verificado no Asaas e recuperado. Nenhum pagamento foi confirmado.');
    }

    public function index(Request $request): Response
    {
        Gate::authorize('viewAny', Subscriber::class);

        $filters = $request->validate([
            'status' => ['nullable', Rule::in(['sending', 'unknown', 'linked', 'issued', 'received', 'awaiting_verify', 'ignored'])],
            'section' => ['nullable', Rule::in(['customers', 'charges', 'webhooks', 'discrepancies', 'refunds'])],
        ]);
        $status = $filters['status'] ?? '';
        $section = $filters['section'] ?? 'customers';

        $availability = [
            'customers' => Schema::hasTable('asaas_customer_attempts'),
            'charges' => Schema::hasTable('asaas_issuance_attempts'),
            'webhooks' => Schema::hasTable('asaas_webhook_events'),
            'subscribers' => Schema::hasColumn('subscribers', 'asaas_customer_id'),
            'discrepancies' => Schema::hasTable('asaas_payment_discrepancies'),
            'refunds' => Schema::hasTable('asaas_refund_reviews'),
            'refund_ledger' => Schema::hasTable('asaas_refund_ledger_entries'),
        ];

        $customers = $availability['customers'] && $availability['subscribers']
            ? DB::table('asaas_customer_attempts as a')
                ->leftJoin('subscribers as s', 's.id', '=', 'a.subscriber_id')
                ->select(['a.id', 'a.subscriber_id', 'a.status', 'a.customer_id',
                    'a.created_at', 'a.updated_at', 's.legal_name as subscriber_name'])
                ->when($status !== '', fn ($q) => $q->where('a.status', $status))
                ->orderByDesc('a.id')->paginate(15, ['*'], 'customers_page')->withQueryString()
            : null;

        $charges = $availability['charges']
            ? DB::table('asaas_issuance_attempts as a')
                ->leftJoin('invoices as i', 'i.id', '=', 'a.invoice_id')
                ->leftJoin('subscriptions as sub', 'sub.id', '=', 'i.subscription_id')
                ->leftJoin('subscribers as s', 's.id', '=', 'sub.subscriber_id')
                ->select(['a.id', 'a.invoice_id', 'a.status', 'a.payment_id',
                    'a.created_at', 'a.updated_at', 's.legal_name as subscriber_name'])
                ->when($status !== '', fn ($q) => $q->where('a.status', $status))
                ->orderByDesc('a.id')->paginate(15, ['*'], 'charges_page')->withQueryString()
            : null;

        $webhooks = $availability['webhooks']
            ? DB::table('asaas_webhook_events')
                ->select(['id', 'event_id', 'event_type', 'payment_reference',
                    'status', 'received_at'])
                ->when($status !== '', fn ($q) => $q->where('status', $status))
                ->orderByDesc('id')->paginate(15, ['*'], 'webhooks_page')->withQueryString()
            : null;

        $discrepancies = $availability['discrepancies']
            ? DB::table('asaas_payment_discrepancies as d')
                ->join('invoices as i', 'i.id', '=', 'd.invoice_id')
                ->leftJoin('subscriptions as sub', 'sub.id', '=', 'i.subscription_id')
                ->leftJoin('subscribers as s', 's.id', '=', 'sub.subscriber_id')
                ->select(['d.id', 'd.invoice_id', 'd.payment_reference', 'd.remote_status',
                    'd.category', 'd.review_status', 'd.checked_at', 's.legal_name as subscriber_name'])
                ->orderByDesc('d.checked_at')->paginate(15, ['*'], 'discrepancies_page')->withQueryString()
            : null;

        $eligibleInvoices = $availability['discrepancies']
            ? DB::table('invoices')->where('provider', 'asaas')
                ->whereNotNull('provider_reference')->orderByDesc('id')->limit(30)
                ->get(['id', 'provider_reference']) : collect();

        $refunds = $availability['refunds']
            ? DB::table('asaas_refund_reviews as r')
                ->leftJoin('invoices as i', 'i.id', '=', 'r.invoice_id')
                ->leftJoin('subscriptions as sub', 'sub.id', '=', 'i.subscription_id')
                ->leftJoin('subscribers as s', 's.id', '=', 'sub.subscriber_id')
                ->select(['r.id', 'r.invoice_id', 'r.payment_reference', 'r.done_amount',
                    'r.pending_amount', 'r.cancelled_amount', 'r.refund_count',
                    'r.refunds_summary', 'r.checked_at', 's.legal_name as subscriber_name'])
                ->orderByDesc('r.checked_at')->paginate(15, ['*'], 'refunds_page')->withQueryString()
            : null;

        $counts = [];
        foreach ([
            'customers' => 'asaas_customer_attempts',
            'charges' => 'asaas_issuance_attempts',
            'webhooks' => 'asaas_webhook_events',
        ] as $name => $table) {
            $counts[$name] = $availability[$name]
                ? DB::table($table)->whereIn('status', ['unknown', 'awaiting_verify'])->count()
                : null;
        }

        $counts['discrepancies'] = $availability['discrepancies']
            ? DB::table('asaas_payment_discrepancies')->where('review_status', 'open')->count() : null;

        $ledger = $availability['refund_ledger']
            ? DB::table('asaas_refund_ledger_entries')
                ->select('invoice_id')->selectRaw('SUM(amount) as amount')
                ->groupBy('invoice_id')->get() : collect();

        $counts['refunds'] = $availability['refunds']
            ? DB::table('asaas_refund_reviews')->where('pending_amount', '>', 0)->count() : null;

        return Inertia::render('AsaasOperations', [
            'filters' => ['status' => $status, 'section' => $section],
            'availability' => $availability,
            'counts' => $counts,
            'customers' => $customers,
            'charges' => $charges,
            'webhooks' => $webhooks,
            'discrepancies' => $discrepancies,
            'refunds' => $refunds,
            'ledger' => $ledger,
            'eligibleInvoices' => $eligibleInvoices,
            'enabled' => [
                'api' => config('asaas.api_enabled') === true,
                'webhook' => config('asaas.webhook_enabled') === true,
                'registration' => config('asaas.customer_registration_enabled') === true,
                'issuance' => config('asaas.issuance_enabled') === true,
                'reconciliation' => config('asaas.reconciliation_enabled') === true,
                'recovery' => config('asaas.recovery_enabled') === true,
                'discrepancy_review' => config('asaas.discrepancy_review_enabled') === true,
                'refund_review' => config('asaas.refund_review_enabled') === true,
                'refund_ledger' => config('asaas.refund_ledger_enabled') === true,
            ],
        ]);
    }
}

