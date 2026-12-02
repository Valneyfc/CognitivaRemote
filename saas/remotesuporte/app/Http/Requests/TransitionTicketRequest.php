<?php

namespace App\Http\Requests;

use App\Enums\TenantPermission;
use App\Enums\TicketStatus;
use App\Services\TenantAuthorizationService;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

final class TransitionTicketRequest extends FormRequest
{
    public function authorize(): bool
    {
        $user = $this->user();
        $authorization = app(TenantAuthorizationService::class);

        return $user && $user->is_active && (
            $authorization->allows($user, TenantPermission::TicketsUpdateAll)
            || $authorization->allows($user, TenantPermission::TicketsUpdateAssigned)
        );
    }

    public function rules(): array
    {
        return [
            'status' => ['required', Rule::enum(TicketStatus::class)],
            'note' => ['nullable', 'string', 'max:5000'],
        ];
    }
}

