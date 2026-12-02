<?php

namespace App\Http\Middleware;

use App\Models\User;
use App\Services\MfaPolicy;
use App\Services\MfaService;
use App\Services\TenantContext;
use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Schema;
use Symfony\Component\HttpFoundation\Response;

final class EnsureMfaPolicy
{
    public function handle(Request $request, Closure $next): Response
    {
        /** @var User|null $user */
        $user = $request->user();
        if (! $user) {
            return $next($request);
        }

        $role = $request->is('tenant/*') && app(TenantContext::class)->active()
            ? app(TenantContext::class)->role() : null;
        if (! app(MfaPolicy::class)->requiredForContext($user, $role)) {
            return $next($request);
        }

        if (! Schema::hasColumns('users', [
            'mfa_secret', 'mfa_recovery_codes', 'mfa_last_step', 'mfa_session_version',
        ]) || ! Schema::hasTable('audit_logs')) {
            abort(503, 'A estrutura de segurança multifator ainda não está disponível.');
        }

        if (! app(MfaService::class)->enabled($user)) {
            if ($request->expectsJson()) {
                abort(403, 'Ative a autenticação multifator para acessar este ambiente.');
            }

            return redirect()->route('account.mfa.setup');
        }

        return $next($request);
    }
}

