<?php

namespace App\Http\Controllers;

use App\Enums\SubscriptionStatus;
use App\Models\Subscriber;
use App\Models\Subscription;
use App\Services\SubscriptionService;
use App\Services\SubscriptionLifecycleService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

class SubscriptionController extends Controller
{
    public function index(Request $request): Response
    {
        Gate::authorize('viewAny', Subscription::class);
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::enum(SubscriptionStatus::class)],
            'candidate' => ['nullable', 'string', 'max:180'],
        ]);
        $available = Schema::hasTable('subscriptions');
        $search = $filters['search'] ?? '';
        $status = $filters['status'] ?? '';
        $candidate = $filters['candidate'] ?? '';

        return Inertia::render('Subscriptions', [
            'available' => $available,
            'filters' => compact('search', 'status', 'candidate'),
            'subscriptions' => $available ? Subscription::query()
                ->with(['subscriber:id,legal_name,status', 'plan:id,name'])
                ->when($search !== '', fn ($q) => $q->whereHas('subscriber', fn ($s) => $s->where('legal_name', 'like', '%'.$search.'%')))
                ->when($status !== '', fn ($q) => $q->where('status', $status))
                ->orderByDesc('id')->paginate(15)->withQueryString() : null,
            'overdueCandidates' => $available ? Subscription::query()
                ->where('status', 'active')
                ->whereHas('subscriber', fn ($q) => $q->where('status', 'active'))
                ->whereHas('invoices', fn ($q) => $q->whereIn('status', ['pending', 'overdue'])
                    ->whereDate('due_at', '<', now('America/Fortaleza')->toDateString()))
                ->count() : null,
            'eligible' => $available ? Subscriber::query()
                ->whereDoesntHave('subscriptions', fn ($q) => $q->where('status', '!=', 'cancelled'))
                ->whereHas('plan', fn ($q) => $q->where('is_active', true)->whereNull('deleted_at'))
                ->where(fn ($q) => $q->where('status', 'active')
                    ->orWhere(fn ($s) => $s->where('status', 'trial')
                        ->whereDate('trial_ends_at', '>=', now('America/Fortaleza')->toDateString())))
                ->when($candidate !== '', fn ($q) => $q->where('legal_name', 'like', '%'.$candidate.'%'))
                ->with('plan:id,name,monthly_price,annual_price')
                ->orderBy('legal_name')->orderBy('id')->limit(50)
                ->get(['id', 'legal_name', 'plan_id', 'billing_cycle']) : [],
        ]);
    }

    public function transition(Request $request, Subscription $subscription, SubscriptionLifecycleService $lifecycle): RedirectResponse
    {
        Gate::authorize('update', $subscription);
        $data = $request->validate([
            'status' => ['required', Rule::enum(SubscriptionStatus::class)],
            'reason' => ['required', 'string', 'min:10', 'max:500'],
            'acknowledge_access_impact' => ['required', 'accepted'],
        ]);
        $lifecycle->transition($subscription, SubscriptionStatus::from($data['status']), $data['reason']);

        return to_route('admin.subscriptions.index')
            ->with('success', 'Situação comercial atualizada e auditada. O acesso tenant será revalidado nas próximas requisições.');
    }

    public function store(Request $request, SubscriptionService $service): RedirectResponse
    {
        Gate::authorize('create', Subscription::class);
        abort_unless(Schema::hasTable('subscriptions'), 503);
        $data = $request->validate([
            'subscriber_id' => ['required', 'integer', Rule::exists('subscribers', 'id')->whereNull('deleted_at')],
        ]);
        $service->contract(Subscriber::query()->findOrFail($data['subscriber_id']));

        return to_route('admin.subscriptions.index');
    }
}

