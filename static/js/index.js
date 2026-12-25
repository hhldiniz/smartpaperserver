$(document).ready(function () {
    $(".modal").modal();
    let resultCollection = $(".result_collection_container");
    let searchForm = $("#search_form");
    let backToSearch = $("#back_to_search");
    backToSearch.hide();
    backToSearch.click(()=>{
        searchForm.show();
        resultCollection.hide();
    });
    resultCollection.hide();
    searchForm.show();
    $("#submit_search").click(()=> {
        searchForm.trigger("submit");
    });
    // Also covers the Enter key, which would otherwise navigate to the raw JSON response.
    searchForm.on("submit", event=>{
        event.preventDefault();
        $.ajax({
            url: "/",
            method: "POST",
            data: {"key": $("#key").val(), "hidden": $("#search_hidden").val()},
            success: data=>{
                data = JSON.parse(data);
                $(".result_collection .collection-item").remove();
                // One list of articles per source, each article with a list of names.
                let names = data.flat().flatMap(article=>article["name"]);
                if(names.length === 0)
                    names.push("Nenhum resultado encontrado");
                for(let name of names)
                    $("<li class=\"collection-item\">").text(name).appendTo(".result_collection");
                resultCollection.show();
                searchForm.hide();
                backToSearch.show();
            },
            error: err=>{
                console.error(err);
                M.toast({html: "Não foi possível realizar a busca"});
            }
        });
    });

    $("#authenticate_btn").click(()=>{
        let data = {
            "username": $("#username").val(),
            "password": $("#password").val(),
            "remember": $("#remember_switch").val(),
            "hidden": $("#login_hidden").val()
        };
        $.ajax({
            data: data,
            method: "POST",
            url: "/authenticate",
            success: data=>{
                data = JSON.parse(data);
                if(data[0]["result"])
                    window.location.reload();
                else
                    M.toast({html: "Usuário ou senha inválidos"});
            },
            error: err=>{
                console.log(err);
            }
        });
    });
});
