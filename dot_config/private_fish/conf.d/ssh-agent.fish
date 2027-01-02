# ssh-agent.socket が存在し、SSH_AUTH_SOCK が未設定のときだけ設定する
if test -z "$SSH_AUTH_SOCK"; and set -q XDG_RUNTIME_DIR; and test -S "$XDG_RUNTIME_DIR/ssh-agent.socket"
    set -gx SSH_AUTH_SOCK "$XDG_RUNTIME_DIR/ssh-agent.socket"
end
