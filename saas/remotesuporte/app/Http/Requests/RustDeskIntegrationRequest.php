<?php

namespace App\Http\Requests;

use App\Enums\RustDeskEdition;
use App\Enums\RustDeskIntegrationStatus;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class RustDeskIntegrationRequest extends FormRequest
{
    public function authorize(): bool
    {
        return $this->user()?->can(
            'tenant.settings.manage'
        ) ?? false;
    }

    public function rules(): array
    {
        return [
            'name' => [
                'required',
                'string',
                'max:120',
            ],

            'edition' => [
                'required',
                Rule::enum(RustDeskEdition::class),
            ],

            'id_server' => [
                'required',
                'string',
                'max:255',
            ],

            'relay_server' => [
                'nullable',
                'string',
                'max:255',
            ],

            'public_key' => [
                'nullable',
                'string',
                'max:255',
            ],

            'status' => [
                'required',
                Rule::enum(RustDeskIntegrationStatus::class),
            ],

            'notes' => [
                'nullable',
                'string',
                'max:2000',
            ],
        ];
    }

    public function attributes(): array
    {
        return [
            'name' => 'nome da infraestrutura',
            'edition' => 'edição',
            'id_server' => 'servidor ID',
            'relay_server' => 'servidor relay',
            'public_key' => 'chave pública',
            'status' => 'situação',
            'notes' => 'observações',
        ];
    }
}

