<?php

namespace App\Http\Controllers;

use App\Enums\InvoiceStatus;
use App\Models\Invoice;
use App\Models\Subscription;
use App\Services\InvoiceService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

class InvoiceController extends Controller
{
    public function index(Request $request): Response
    {
        Gate::authorize('viewAny', Invoice::class);
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::enum(InvoiceStatus::class)],
            'candidate' => ['nullable', 'string', 'max:180'],
        ]);
        $search = $filters['search'] ?? '';
        $status = $filters['status'] ?? '';
        $candidate = $filters['candidate'] ?? '';
        $available = Schema::hasTable('subscriptions') && Schema::hasTable('invoices');

        return Inertia::render('Invoices', [
            'available' => $available,
            'filters' => compact('search', 'status', 'candidate'),
            'invoices' => $available ? Invoice::query()
                ->with(['subscription:id,subscriber_id', 'subscription.subscriber:id,legal_name'])
                ->when($search !== '', fn ($q) => $q->whereHas('subscription.subscriber', fn ($s) => $s->where('legal_name', 'like', '%'.$search.'%')))
                ->when($status !== '', fn ($q) => $q->where('status', $status))
                ->orderByDesc('id')->paginate(15)->withQueryString() : null,
            'eligible' => $available ? Subscription::query()
                ->where('status', 'active')->where('currency', 'BRL')->whereNotNull('next_due_at')
                ->whereColumn('next_due_at', '>=', 'starts_at')
                ->whereHas('subscriber', fn ($q) => $q->where('status', 'active')->whereNull('deleted_at'))
                ->when($candidate !== '', fn ($q) => $q->whereHas('subscriber', fn ($s) => $s->where('legal_name', 'like', '%'.$candidate.'%')))
                ->with('subscriber:id,legal_name')->orderBy('next_due_at')->orderBy('id')->limit(50)
                ->get(['id', 'subscriber_id', 'billing_cycle', 'contracted_price', 'next_due_at']) : [],
        ]);
    }

    public function store(Request $request, InvoiceService $service): RedirectResponse
    {
        Gate::authorize('create', Invoice::class);
        abort_unless(Schema::hasTable('subscriptions') && Schema::hasTable('invoices'), 503);
        $data = $request->validate([
            'subscription_id' => ['required', 'integer', Rule::exists('subscriptions', 'id')],
            'period_start' => ['required', 'date_format:Y-m-d'],
            'discount' => ['nullable', 'string', 'regex:/\A(0|[1-9][0-9]{0,9})(\.[0-9]{1,2})?\z/'],
        ]);
        $service->generate(Subscription::query()->findOrFail($data['subscription_id']), $data['period_start'], $data['discount'] ?? '0.00');

        return to_route('admin.invoices.index');
    }
}

