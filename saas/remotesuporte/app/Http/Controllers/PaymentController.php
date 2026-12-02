<?php

namespace App\Http\Controllers;

use App\Enums\PaymentStatus;
use App\Models\Invoice;
use App\Models\Payment;
use App\Services\MoneyService;
use App\Services\PaymentService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

class PaymentController extends Controller
{
    private const METHODS = ['pix', 'bank_transfer', 'cash', 'boleto', 'other'];

    private function available(): bool
    {
        return Schema::hasTable('subscriptions') && Schema::hasTable('invoices') && Schema::hasTable('payments');
    }

    public function index(Request $request): Response
    {
        Gate::authorize('viewAny', Payment::class);
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::enum(PaymentStatus::class)],
            'method' => ['nullable', Rule::in(self::METHODS)],
            'candidate' => ['nullable', 'string', 'max:180'],
        ]);
        $search = $filters['search'] ?? '';
        $status = $filters['status'] ?? '';
        $method = $filters['method'] ?? '';
        $candidate = $filters['candidate'] ?? '';
        $available = $this->available();

        $eligible = $available ? Invoice::query()
            ->whereIn('status', ['pending', 'overdue'])->where('currency', 'BRL')
            ->when($candidate !== '', fn ($q) => $q->whereHas('subscription.subscriber', fn ($s) => $s->where('legal_name', 'like', '%'.$candidate.'%')))
            ->with(['subscription:id,subscriber_id', 'subscription.subscriber:id,legal_name'])
            ->with(['payments' => fn ($q) => $q->where('status', 'confirmed')->select(['id', 'invoice_id', 'amount', 'currency'])])
            ->orderBy('due_at')->orderBy('id')->limit(50)->get()
            ->map(function (Invoice $invoice) {
                $paidCents = 0;
                foreach ($invoice->payments as $payment) {
                    if ($payment->currency !== $invoice->currency) {
                        throw new \LogicException('Moeda incompatível na conciliação.');
                    }
                    $paidCents += MoneyService::toCents($payment->amount);
                }
                $balance = max(0, MoneyService::toCents($invoice->total) - $paidCents);

                return [
                    'id' => $invoice->id,
                    'company' => $invoice->subscription?->subscriber?->legal_name,
                    'balance' => MoneyService::fromCents($balance),
                    'due_at' => $invoice->due_at->toDateString(),
                ];
            })->filter(fn ($invoice) => $invoice['balance'] !== '0.00')->values() : [];

        return Inertia::render('Payments', [
            'available' => $available,
            'filters' => compact('search', 'status', 'method', 'candidate'),
            'eligible' => $eligible,
            'payments' => $available ? Payment::query()
                ->with(['invoice:id,subscription_id,status', 'invoice.subscription:id,subscriber_id', 'invoice.subscription.subscriber:id,legal_name'])
                ->when($search !== '', fn ($q) => $q->whereHas('invoice.subscription.subscriber', fn ($s) => $s->where('legal_name', 'like', '%'.$search.'%')))
                ->when($status !== '', fn ($q) => $q->where('status', $status))
                ->when($method !== '', fn ($q) => $q->where('method', $method))
                ->orderByDesc('id')->paginate(15)->withQueryString() : null,
        ]);
    }

    public function store(Request $request, PaymentService $service): RedirectResponse
    {
        Gate::authorize('create', Payment::class);
        abort_unless($this->available(), 503);
        $data = $request->validate([
            'invoice_id' => ['required', 'integer', Rule::exists('invoices', 'id')],
            'amount' => ['required', 'string', 'regex:/\A(0|[1-9][0-9]{0,9})(\.[0-9]{1,2})?\z/'],
            'reference' => ['required', 'string', 'max:120'],
            'method' => ['required', Rule::in(self::METHODS)],
            'verified' => ['accepted'],
        ]);
        $service->recordVerifiedManual(Invoice::query()->findOrFail($data['invoice_id']), $data['amount'], $data['reference'], $data['method']);

        return to_route('admin.payments.index');
    }

    public function refund(Request $request, int $payment, PaymentService $service): RedirectResponse
    {
        Gate::authorize('create', Payment::class);
        abort_unless($this->available(), 503);
        $record = Payment::query()->findOrFail($payment);
        Gate::authorize('refund', $record);
        $request->validate(['verified' => ['accepted']]);
        $service->recordVerifiedRefund($record);

        return to_route('admin.payments.index');
    }
}

