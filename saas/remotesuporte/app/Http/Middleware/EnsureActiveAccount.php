<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Schema;
use Symfony\Component\HttpFoundation\Response;

final class EnsureActiveAccount
{
    public function handle(Request $request, Closure $next): Response
    {
        $user = $request->user();

        // Existing installations remain compatible until the migration is applied.
        if ($user && $user->is_active === false) {
            Auth::logout();
            $request->session()->invalidate();
            $request->session()->regenerateToken();

            if ($request->expectsJson()) {
                abort(403, 'Conta desativada.');
            }

            return redirect()->route('login');
        }

        // Rotate a per-account security version on MFA and password changes.
        // This invalidates old sessions regardless of the session storage driver.
        if ($user && Schema::hasColumn('users', 'mfa_session_version')
            && is_string($user->mfa_session_version) && $user->mfa_session_version !== ''
            && ! hash_equals($user->mfa_session_version, (string) $request->session()->get('mfa.session_version', ''))) {
            Auth::logout();
            $request->session()->invalidate();
            $request->session()->regenerateToken();

            if ($request->expectsJson()) {
                abort(401, 'Sua sessão precisa ser autenticada novamente.');
            }

            return redirect()->route('login');
        }

        return $next($request);
    }
}

