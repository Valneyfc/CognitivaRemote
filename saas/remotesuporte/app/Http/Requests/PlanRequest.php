<?php

namespace App\Http\Requests;

use App\Models\Plan;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class PlanRequest extends FormRequest
{
    public function authorize(): bool
    {
        $plan = $this->route('plan');

        return $this->user()?->can(
            $plan instanceof Plan ? 'update' : 'create',
            $plan instanceof Plan ? $plan : Plan::class
        ) ?? false;
    }

    public function rules(): array
    {
        $plan = $this->route('plan');
        $slug = Rule::unique('plans', 'slug');
        if ($plan instanceof Plan) {
            $slug->ignore($plan->getKey());
        }

        return [
            'name' => ['required', 'string', 'max:120'],
            'slug' => ['required', 'string', 'max:120', 'regex:/^[a-z0-9]+(?:-[a-z0-9]+)*$/', $slug],
            'description' => ['nullable', 'string', 'max:5000'],
            'monthly_price' => ['required', 'numeric', 'decimal:0,2', 'min:0', 'max:9999999999.99'],
            'annual_price' => ['required', 'numeric', 'decimal:0,2', 'min:0', 'max:9999999999.99'],
            'max_customers' => ['nullable', 'integer', 'min:1', 'max:4294967295'],
            'max_devices' => ['nullable', 'integer', 'min:1', 'max:4294967295'],
            'max_technicians' => ['nullable', 'integer', 'min:1', 'max:4294967295'],
            'trial_days' => ['required', 'integer', 'min:0', 'max:65535'],
            'white_label' => ['required', 'boolean'],
            'is_active' => ['required', 'boolean'],
            'sort_order' => ['required', 'integer', 'min:0', 'max:4294967295'],
        ];
    }

    public function attributes(): array
    {
        return [
            'name' => 'nome',
            'slug' => 'identificador',
            'description' => 'descrição',
            'monthly_price' => 'preço mensal',
            'annual_price' => 'preço anual',
            'max_customers' => 'limite de clientes',
            'max_devices' => 'limite de equipamentos',
            'max_technicians' => 'limite de técnicos',
            'trial_days' => 'dias de avaliação',
            'white_label' => 'marca própria',
            'is_active' => 'situação',
            'sort_order' => 'ordem de exibição',
        ];
    }
}

