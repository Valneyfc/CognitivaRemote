<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Support\Facades\Gate;
use Illuminate\Validation\Rule;

final class UpdatePlatformSettingsRequest extends FormRequest
{
    public function authorize(): bool
    {
        return Gate::allows('platform.settings.manage');
    }

    public static function settingsRules(): array
    {
        return [
            'platform_name' => ['required', 'string', 'max:120'],
            'legal_name' => ['nullable', 'string', 'max:180'],
            'tax_id' => ['nullable', 'string', 'regex:/^[0-9]{14}$/'],
            'contact_email' => ['nullable', 'email', 'max:254'],
            'support_email' => ['nullable', 'email', 'max:254'],
            'contact_phone' => ['nullable', 'string', 'max:30'],
            'primary_color' => ['required', 'regex:/^#[0-9a-fA-F]{6}$/'],
            'locale' => ['required', Rule::in(['pt_BR'])],
            'currency' => ['required', Rule::in(['BRL'])],
            'timezone' => ['required', Rule::in(['America/Fortaleza'])],
            'billing_grace_days' => ['required', 'integer', 'min:0', 'max:90'],
            'billing_due_days' => ['required', 'integer', 'min:1', 'max:28'],
            'notification_preferences' => ['required', 'boolean'],
            'maintenance_message' => ['nullable', 'string', 'max:1000'],
        ];
    }

    public function rules(): array
    {
        return self::settingsRules();
    }
}

