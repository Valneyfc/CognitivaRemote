<?php

namespace App\Http\Controllers;

use App\Http\Requests\PlanRequest;
use App\Models\Plan;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Gate;
use Inertia\Inertia;
use Inertia\Response;

class PlanController extends Controller
{
    public function index(Request $request): Response
    {
        Gate::authorize('viewAny', Plan::class);

        $filters = $request->validate([
            'search' => ['nullable', 'string', 'max:120'],
            'status' => ['nullable', 'in:active,inactive'],
        ]);

        $plans = Plan::query()
            ->when($filters['search'] ?? null, function ($query, $search) {
                $query->where(function ($query) use ($search) {
                    $query->where('name', 'like', '%'.$search.'%')
                        ->orWhere('slug', 'like', '%'.$search.'%');
                });
            })
            ->when($filters['status'] ?? null, fn ($query, $status) => $query->where('is_active', $status === 'active'))
            ->orderBy('sort_order')
            ->orderBy('id')
            ->paginate(15)
            ->withQueryString();

        return Inertia::render('Plans', [
            'plans' => $plans,
            'filters' => [
                'search' => $filters['search'] ?? '',
                'status' => $filters['status'] ?? '',
            ],
        ]);
    }

    public function store(PlanRequest $request): RedirectResponse
    {
        Gate::authorize('create', Plan::class);
        Plan::create($request->validated());

        return to_route('admin.plans.index')->with('success', 'Plano cadastrado com sucesso.');
    }

    public function update(PlanRequest $request, Plan $plan): RedirectResponse
    {
        Gate::authorize('update', $plan);
        $plan->update($request->validated());

        return to_route('admin.plans.index')->with('success', 'Plano atualizado com sucesso.');
    }

    public function destroy(Plan $plan): RedirectResponse
    {
        Gate::authorize('delete', $plan);
        $plan->delete();

        return to_route('admin.plans.index')->with('success', 'Plano removido com sucesso.');
    }
}

