<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\SoftDeletes;

final class Device extends TenantModel
{
    use SoftDeletes;

    protected $fillable = ['name', 'asset_tag', 'manufacturer', 'model', 'operating_system', 'responsible', 'location', 'notes', 'is_active'];

    protected function casts(): array
    {
        return ['is_active' => 'boolean'];
    }

    /** @return BelongsTo<RustDeskIntegration, $this> */
    public function rustdeskIntegration(): BelongsTo
    {
        return $this->belongsTo(RustDeskIntegration::class, 'rustdesk_integration_id');
    }

    /** @return BelongsTo<Customer, $this> */
    public function customer(): BelongsTo
    {
        return $this->belongsTo(Customer::class);
    }

    /** @return BelongsTo<Branch, $this> */
    public function branch(): BelongsTo
    {
        return $this->belongsTo(Branch::class);
    }

    /** @return BelongsTo<DeviceCategory, $this> */
    public function category(): BelongsTo
    {
        return $this->belongsTo(DeviceCategory::class);
    }
}

