<?php

namespace App\Http\Controllers;

use App\Enums\SubscriberStatus;
use App\Http\Requests\SubscriberRequest;
use App\Models\Plan;
use App\Models\Subscriber;
use App\Services\TenantRegistrationService;
use Illuminate\Http\RedirectResponse;
use Illuminate\Support\Facades\DB;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\ValidationException;
use Illuminate\Validation\Rule;
use Inertia\Inertia;
use Inertia\Response;

class SubscriberController extends Controller
{
    public function index(Request $request): Response
    {
        Gate::authorize('viewAny', Subscriber::class);
        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:180'],
            'status' => ['nullable', Rule::enum(SubscriberStatus::class)],
            'plan_id' => ['nullable', 'integer', 'exists:plans,id'],
        ]);

        $subscribers = Subscriber::query()->with('plan:id,name,is_active,deleted_at')
            ->when(($filters['search'] ?? '') !== '', function ($query) use ($filters) {
                $search = $filters['search'];
                $query->where(function ($query) use ($search) {
                    $query->where('legal_name', 'like', '%'.$search.'%')
                        ->orWhere('trade_name', 'like', '%'.$search.'%')
                        ->orWhere('email', 'like', '%'.$search.'%');
                    $tax = preg_replace('/[.\/\-\s]/', '', $search);
                    if ($tax !== '' && ctype_digit($tax)) {
                        $query->orWhere('tax_id', 'like', '%'.$tax.'%');
                    }
                });
            })
            ->when($filters['status'] ?? null, fn ($query, $status) => $query->where('status', $status))
            ->when($filters['plan_id'] ?? null, fn ($query, $id) => $query->where('plan_id', $id))
            ->orderBy('legal_name')->orderBy('id')->paginate(15)->withQueryString();

        return Inertia::render('Subscribers', [
            'subscribers' => $subscribers,
            'filters' => [
                'search' => $filters['search'] ?? '',
                'status' => $filters['status'] ?? '',
                'plan_id' => $filters['plan_id'] ?? null,
            ],
            'plans' => Plan::query()->withTrashed()->orderBy('sort_order')->orderBy('id')
                ->get(['id', 'name', 'is_active', 'deleted_at', 'trial_days']),
            'statuses' => [
                ['value' => 'trial', 'label' => 'Avaliação'],
                ['value' => 'active', 'label' => 'Ativo'],
                ['value' => 'overdue', 'label' => 'Inadimplente'],
                ['value' => 'suspended', 'label' => 'Suspenso'],
                ['value' => 'cancelled', 'label' => 'Cancelado'],
            ],
        ]);
    }

    public function store(SubscriberRequest $request, TenantRegistrationService $registration): RedirectResponse
    {
        Gate::authorize('create', Subscriber::class);

        DB::transaction(function () use ($request, $registration): void {
            $subscriber = Subscriber::create($request->validated());
            if (in_array($subscriber->status, [SubscriberStatus::Active, SubscriberStatus::Trial], true)) {
                $registration->register($subscriber);
            }
        });

        return to_route('admin.subscribers.index')->with('success', 'Assinante cadastrado; ambiente individual reservado, aguardando provisionamento seguro.');
    }

    public function update(SubscriberRequest $request, Subscriber $subscriber): RedirectResponse
    {
        Gate::authorize('update', $subscriber);
        $data = $request->validated();
        DB::transaction(function () use ($subscriber, $data): void {
            $locked = Subscriber::query()->lockForUpdate()->findOrFail($subscriber->id);
            $hasContract = $locked->subscriptions()
                ->where('status', '!=', 'cancelled')->exists();
            if ($hasContract) {
                foreach (['plan_id', 'billing_cycle', 'contracted_at', 'due_at', 'trial_ends_at', 'status'] as $field) {
                    $current = in_array($field, ['contracted_at', 'due_at', 'trial_ends_at'], true)
                        ? $locked->{$field}?->toDateString()
                        : ($field === 'status' ? $locked->status->value : (string) $locked->{$field});
                    $incoming = (string) ($data[$field] ?? '');
                    if ((string) $current !== $incoming) {
                        throw ValidationException::withMessages([
                            $field => 'Existe assinatura vigente; alterações comerciais exigem fluxo contratual específico.',
                        ]);
                    }
                }
            }
            if ($locked->asaas_customer_id !== null
                && ($data['tax_id'] ?? $locked->tax_id) !== $locked->tax_id) {
                throw ValidationException::withMessages([
                    'tax_id' => 'Documento associado a pagador Asaas. Necessária revisão de vínculo antes da alteração.',
                ]);
            }
            $locked->update($data);
        }, 3);

        return to_route('admin.subscribers.index')->with('success', 'Assinante atualizado com sucesso.');
    }
}

