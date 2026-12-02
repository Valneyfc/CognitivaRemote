<?php

namespace App\Http\Requests;

use App\Models\Contact;
use App\Services\ContactService;
use Illuminate\Foundation\Http\FormRequest;

final class ContactRequest extends FormRequest
{
    public function authorize(): bool
    {
        return $this->user()?->can('create', Contact::class) ?? false;
    }

    public function rules(): array
    {
        return ContactService::rules();
    }
}

