<?php

namespace App\Http\Requests;

use App\Enums\SubscriberStatus;
use App\Models\Subscriber;
use App\Rules\BrazilianTaxId;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class SubscriberRequest extends FormRequest
{
    public function authorize(): bool
    {
        $subscriber = $this->route('subscriber');

        return $this->user()?->can(
            $subscriber instanceof Subscriber ? 'update' : 'create',
            $subscriber instanceof Subscriber ? $subscriber : Subscriber::class
        ) ?? false;
    }

    protected function prepareForValidation(): void
    {
        $tax = $this->input('tax_id');
        $postal = $this->input('postal_code');
        $state = $this->input('state');
        $normalized = [];
        if (is_string($tax)) {
            $normalized['tax_id'] = preg_replace('/[.\/\-\s]/', '', $tax);
        }
        if (is_string($postal)) {
            $normalized['postal_code'] = preg_replace('/[-\s]/', '', $postal);
        }
        if (is_string($state)) {
            $normalized['state'] = strtoupper(trim($state));
        }
        $this->merge($normalized);
    }

    public function rules(): array
    {
        $subscriber = $this->route('subscriber');
        $unique = Rule::unique('subscribers', 'tax_id');
        if ($subscriber instanceof Subscriber) {
            $unique->ignore($subscriber->getKey());
        }

        $plan = Rule::exists('plans', 'id')->where(function ($query) use ($subscriber) {
            $query->where(function ($query) use ($subscriber) {
                $query->where(function ($query) {
                    $query->where('is_active', true)->whereNull('deleted_at');
                });
                if ($subscriber instanceof Subscriber) {
                    $query->orWhere('id', $subscriber->plan_id);
                }
            });
        });

        return [
            'plan_id' => ['required', 'integer', $plan],
            'legal_name' => ['required', 'string', 'max:180'],
            'trade_name' => ['nullable', 'string', 'max:180'],
            'tax_id' => ['required', 'string', new BrazilianTaxId, $unique],
            'state_registration' => ['nullable', 'string', 'max:30'],
            'contact_name' => ['required', 'string', 'max:150'],
            'email' => ['required', 'email:rfc', 'max:254'],
            'phone' => ['nullable', 'string', 'max:25'],
            'postal_code' => ['nullable', 'string', 'regex:/^[0-9]{8}$/D'],
            'street' => ['nullable', 'string', 'max:180'],
            'address_number' => ['nullable', 'string', 'max:20'],
            'complement' => ['nullable', 'string', 'max:100'],
            'district' => ['nullable', 'string', 'max:100'],
            'city' => ['nullable', 'string', 'max:100'],
            'state' => ['nullable', Rule::in(explode(' ', 'AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'))],
            'status' => ['required', Rule::enum(SubscriberStatus::class)],
            'billing_cycle' => ['required', Rule::in(['monthly', 'annual'])],
            'contracted_at' => ['required', 'date_format:Y-m-d'],
            'trial_ends_at' => ['nullable', 'required_if:status,trial', 'date_format:Y-m-d', 'after_or_equal:contracted_at'],
            'due_at' => ['nullable', 'date_format:Y-m-d', 'after_or_equal:contracted_at'],
        ];
    }

    public function attributes(): array
    {
        return [
            'plan_id' => 'plano', 'legal_name' => 'razão social',
            'trade_name' => 'nome fantasia', 'tax_id' => 'CPF/CNPJ',
            'state_registration' => 'inscrição estadual', 'contact_name' => 'responsável',
            'email' => 'e-mail', 'phone' => 'telefone', 'postal_code' => 'CEP',
            'street' => 'logradouro', 'address_number' => 'número',
            'complement' => 'complemento', 'district' => 'bairro', 'city' => 'cidade',
            'state' => 'UF', 'status' => 'situação', 'billing_cycle' => 'periodicidade',
            'contracted_at' => 'data de contratação', 'trial_ends_at' => 'fim da avaliação',
            'due_at' => 'vencimento',
        ];
    }
}

