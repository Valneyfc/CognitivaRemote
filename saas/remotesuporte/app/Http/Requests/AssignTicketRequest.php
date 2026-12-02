<?php

namespace App\Http\Requests;

use App\Enums\TenantPermission;
use App\Services\TenantAuthorizationService;
use Illuminate\Foundation\Http\FormRequest;

final class AssignTicketRequest extends FormRequest
{
    public function authorize(): bool
    {
        $user = $this->user();

        return $user && $user->is_active && app(TenantAuthorizationService::class)->allows($user, TenantPermission::TicketsAssign);
    }

    public function rules(): array
    {
        return [
            'membership_id' => ['required', 'integer', 'min:1'],
            'team_id' => ['nullable', 'integer', 'min:1'],
        ];
    }
}

