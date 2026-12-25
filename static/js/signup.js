$(document).ready(()=>{
    $("#signup_btn").click(()=>{
        if($("#user_password").val() !== $("#user_password_confirmation").val())
        {
            M.toast({html: "As senhas não conferem"});
            return;
        }
        let data = new FormData();
        data.append("name", $("#user_name").val());
        data.append("email", $("#user_email").val());
        data.append("username", $("#user_username").val());
        $.each($("#user_photo")[0].files, (i, file)=>{
           data.append("photo", file);
        });
        data.append("password", $("#user_password").val());
        $.ajax({
            url: "/signup",
            method: "POST",
            cache: false,
            contentType: false,
            processData: false,
            data: data,
            success: data=>{
                data = JSON.parse(data);
                if(data[0]["result"])
                {
                    M.toast({html: "Cadastro realizado"});
                    setTimeout(()=>{
                        window.location.pathname = "/";
                    }, 1000);
                }
                else
                    M.toast({html: "Não foi possível cadastrar: preencha usuário e senha ou escolha outro usuário"});
            },
            error: err=>{
                console.log(err);
            }
        });
    });
});